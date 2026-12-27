//! Banc du remplacement de deux entrées P9 déjà identifiées, sur volumes jetables.
use super::*;
use crate::device::{Event, Persistence, SimControl, SimDevice, SimSnapshot};
use crate::time::{Atime, Clock, Timestamp};
use crate::{Ids, Mode};
use alloc::sync::Arc;

mod protocole;
mod recuperation;
mod utm;

/// Le banc exerce la primitive livrée, `Engine::replace_file`.
fn entree<'a, D: Device>(fs: &Engine<D>, parent: u64, name: &'a str) -> Result<Entry<'a>> {
    let Stat { id, revision, .. } = fs.lookup_at(parent, name)?;
    Ok(Entry { parent, name, id, revision })
}

fn remplacer<D: Device>(fs: &mut Engine<D>, source: Entry, destination: Entry) -> Result<()> {
    fs.replace_file(source, destination)
}

const IDS: Ids = Ids {
    fs: [7; 16],
    lv: [9; 16],
};
const ANCIEN: &[u8] = b"Premiere destination, persistante";
const NOUVEAU: &[u8] = b"Deuxieme version, entierement synchronisee";

/// Adaptateur du banc de snapshots chiffrés. Absent des bibliothèques clientes.
pub(crate) fn remplacer_deux_fichiers_du_banc<D: Device>(fs: &mut Engine<D>) -> Result<()> {
    let racine = fs.root_id();
    let (source, cible) = (entree(fs, racine, "source")?, entree(fs, racine, "cible")?);
    remplacer(fs, source, cible)
}

struct Horloge(i64);
impl Clock for Horloge {
    fn now(&self) -> Timestamp {
        Timestamp::utc(self.0, 0).unwrap()
    }
}

struct Cas {
    image: SimSnapshot,
    source: Entry<'static>,
    destination: Entry<'static>,
    copie: bool,
}

impl Cas {
    fn neuf(secteur: u32, copie: bool, decaler: bool) -> Result<Self> {
        let disque = SimDevice::new(512, secteur)?;
        let mut fs = Engine::format_p9(disque, IDS, Atime::Relative, Some(Arc::new(Horloge(100))))?;
        fs.mkdir("/sortie")?;
        if decaler {
            fs.create("/temoin")?;
        }
        fs.create("/original")?;
        fs.write("/original", 0, NOUVEAU)?;
        fs.create("/sortie/cible")?;
        fs.write("/sortie/cible", 0, ANCIEN)?;
        let nom = if copie {
            fs.create("/candidate")?;
            fs.write("/candidate", 0, NOUVEAU)?;
            "candidate"
        } else {
            "original"
        };
        let source = entree(&fs, fs.root_id(), nom)?;
        let destination = entree(&fs, fs.stat("/sortie")?.id, "cible")?;
        Ok(Self {
            image: fs.unmount()?.control().snapshot(),
            source,
            destination,
            copie,
        })
    }

    fn ouvrir(&self) -> Result<(Engine<SimDevice>, SimControl)> {
        let disque = self.image.device();
        let controle = disque.control();
        let mut fs = Engine::mount_current(disque, IDS, Mode::ReadWrite)?;
        fs.set_clock(Arc::new(Horloge(200)));
        Ok((fs, controle))
    }

    fn verifier<D: Device>(&self, fs: &Engine<D>, publie: bool) -> Result<()> {
        fs.verify()?;
        let cible = fs.stat("/sortie/cible")?;
        let (id, contenu) = if publie {
            (self.source.id, NOUVEAU)
        } else {
            (self.destination.id, ANCIEN)
        };
        assert_eq!(cible.id, id);
        assert_eq!(fs.inspect_id(id, 0, 1024)?, contenu);
        let dates = fs.times_id(id)?;
        assert_eq!(dates.btime, Timestamp::utc(100, 0)?);
        assert_eq!(dates.mtime, Timestamp::utc(100, 0)?);
        assert_eq!(dates.atime, Timestamp::utc(100, 0)?);
        assert_eq!(
            dates.ctime,
            Timestamp::utc(if publie { 200 } else { 100 }, 0)?
        );
        if publie {
            assert!(matches!(fs.stat(self.source.name), Err(Error::NotFound)));
        } else {
            assert_eq!(fs.stat(self.source.name)?.id, self.source.id);
        }
        if self.copie || !publie {
            let original = fs.stat("/original")?;
            assert_eq!(fs.inspect_id(original.id, 0, 1024)?, NOUVEAU);
            if self.copie {
                assert_ne!(original.id, self.source.id);
            }
        }
        Ok(())
    }

    fn interrompre(&self, point: usize, persistance: Persistence) -> Result<SimSnapshot> {
        let (mut fs, ctl) = self.ouvrir()?;
        ctl.trace(Some(point), None);
        assert!(remplacer(&mut fs, self.source, self.destination).is_err());
        ctl.power_cut(persistance)?;
        Ok(ctl.snapshot())
    }
}

fn qualifier(secteur: u32, copie: bool, decaler: bool) -> Result<()> {
    let cas = Cas::neuf(secteur, copie, decaler)?;
    let (mut fs, ctl) = cas.ouvrir()?;
    let ancien = fs.receipt();
    ctl.trace(None, None);
    let absent = Entry { id: cas.destination.id + 1000, ..cas.destination };
    let perimee = Entry { revision: cas.destination.revision + 1, ..cas.destination };
    for refusee in [absent, perimee] {
        assert!(matches!(remplacer(&mut fs, cas.source, refusee), Err(Error::Invalid(_))));
    }
    assert!(ctl.events().is_empty());
    cas.verifier(&fs, false)?;
    remplacer(&mut fs, cas.source, cas.destination)?;
    let nouveau = fs.receipt();
    assert_eq!(nouveau.birth, ancien.birth + 1);
    cas.verifier(&fs, true)?;
    let journal = ctl.events();
    let slot = nouveau.birth % 2;
    let ecriture = journal
        .iter()
        .position(|e| *e == Event::WriteSubmitted(slot))
        .unwrap();
    let f2 = journal
        .iter()
        .position(|e| *e == Event::FlushSubmitted(2))
        .unwrap();
    let stable = journal
        .iter()
        .position(|e| *e == Event::FlushEffect(2))
        .unwrap();
    assert!(journal[..ecriture].contains(&Event::FlushCompleted(1)) && ecriture < f2);
    let precedente = Engine::salvage(ctl.snapshot().device(), IDS, 1 - slot)?;
    cas.verifier(&precedente, false)?;
    assert!(fs.collection_pending()?);
    while fs.collect()? {}
    assert!(!fs.collection_pending()?);
    cas.verifier(&fs, true)?;
    assert_eq!(
        fs.accounting()?.logical_bytes,
        (if copie { 2 } else { 1 }) * NOUVEAU.len() as u128
    );

    for point in 0..journal.len() {
        for (persistance, publie) in [
            (Persistence::None, point >= stable),
            (Persistence::Newest(usize::MAX), point >= ecriture),
        ] {
            let image = cas.interrompre(point, persistance)?;
            let relu = Engine::mount_current(image.device(), IDS, Mode::ReadOnly)?;
            assert_eq!(relu.receipt(), if publie { nouveau } else { ancien });
            cas.verifier(&relu, publie)?;
        }
    }
    let masques = 1u16 << (4096 / secteur);
    for masque in 0..masques {
        let image = cas.interrompre(
            f2,
            Persistence::Sectors {
                block: slot,
                mask: masque as u8,
            },
        )?;
        let relu = Engine::mount_current(image.device(), IDS, Mode::ReadOnly)?;
        cas.verifier(&relu, masque & 1 != 0)?;
        if masque < 2 {
            // Nouvelle coupure au FLUSH du remontage RW avant exposition du volume.
            let disque = image.device();
            let controle = disque.control();
            controle.trace(Some(0), None);
            assert!(Engine::mount_current(disque, IDS, Mode::ReadWrite).is_err());
            assert_eq!(controle.events(), [Event::FlushSubmitted(1)]);
            controle.power_cut(Persistence::None)?;
            let reprise = Engine::mount_current(controle.snapshot().device(), IDS, Mode::ReadOnly)?;
            cas.verifier(&reprise, masque == 1)?;
        }
    }
    // Un secteur logique déclaré ne garantit pas son indivisibilité à la coupure.
    let dechiree = cas.interrompre(
        f2,
        Persistence::Prefix {
            block: slot,
            bytes: 96,
        },
    )?;
    for mode in [Mode::ReadOnly, Mode::ReadWrite] {
        let disque = dechiree.device();
        let controle = disque.control();
        controle.trace(None, None);
        assert!(matches!(
            Engine::mount_current(disque, IDS, mode),
            Err(Error::Corrupt(_))
        ));
        assert!(controle.events().is_empty());
        assert!(controle.snapshot().bytes()? == dechiree.bytes()?);
    }
    let diagnostic = dechiree.device();
    let controle = diagnostic.control();
    controle.trace(None, None);
    let secours = Engine::salvage(diagnostic, IDS, 1 - slot)?;
    assert_eq!(secours.receipt(), ancien);
    cas.verifier(&secours, false)?;
    assert!(controle.events().is_empty());
    assert!(controle.snapshot().bytes()? == dechiree.bytes()?);
    println!(
        "secteur={secteur} copie={copie} slot={slot} générations={}/{} frontières={} masques={masques} déchirure=96 montage=refusé secours=ancien",
        ancien.birth,
        nouveau.birth,
        journal.len()
    );
    Ok(())
}

#[test]
fn publication_et_recuperation_p9() -> Result<()> {
    for secteur in [512, 4096] {
        for copie in [false, true] {
            for decaler in [false, true] {
                qualifier(secteur, copie, decaler)?;
            }
        }
    }
    Ok(())
}
