// SPDX-License-Identifier: MPL-2.0
//! Remplacement d'un fichier par un autre, déjà complet et synchronisé.
use super::*;

/// Un nom et l'objet que l'appelant y a vu. L'autorité sur le répertoire et
/// sur les deux fichiers appartient au service appelant.
#[derive(Clone, Copy, Debug)]
pub struct Entry<'a> {
    pub parent: u64,
    pub name: &'a str,
    pub id: u64,
    pub revision: u64,
}

impl Entry<'_> {
    fn file(self, v: &impl View) -> Result<Object> {
        if !valid_name(self.name) || by_id(v, self.parent)?.stat.kind != Kind::Directory {
            return Err(Error::Invalid("parent ou nom du remplacement"));
        }
        let value =
            get(v, Family::Names, &name_key(self.parent, self.name))?.ok_or(Error::NotFound)?;
        if number(&value)? != self.id {
            return Err(Error::Invalid("identité du remplacement périmée"));
        }
        let file = live(v, self.id)?;
        if file.stat.kind != Kind::File {
            return Err(Error::IsDirectory);
        }
        if file.stat.revision != self.revision {
            return Err(Error::Invalid("révision du remplacement périmée"));
        }
        Ok(file)
    }
}

impl<D: Device> Engine<D> {
    /// Donner au fichier `source` le nom de `target`, en une seule génération.
    /// Une coupure laisse sous ce nom l'ancien fichier entier ou le nouveau
    /// entier. L'ancien contenu attend ensuite la collecte ordinaire.
    pub fn replace_file(&mut self, source: Entry, target: Entry) -> Result<()> {
        if self.atime_policy().is_none() || source.id == target.id {
            return Err(Error::Invalid("remplacement de deux fichiers P9 distincts"));
        }
        self.transact(false, |tx| {
            let mut new = source.file(tx)?;
            let mut old = target.file(tx)?;
            let revision = generation(tx)?;

            // Même retrait que unlink, sans jamais libérer le nom.
            tx.resize_logical(old.stat.size, 0)?;
            let key = old.stat.id.to_le_bytes();
            if let Some((first, _)) = data::first_extent(tx, old.stat.id, 0)? {
                old.dead = true;
                old.parent = 0;
                old.name.clear();
                old.stat.revision = revision;
                old.times.ctime = tx.now;
                save_object(tx, &old)?;
                tx.put(Family::Garbage, key.to_vec(), gc_value(first))?;
            } else {
                tx.remove(Family::Objects, &key)?;
            }
            tx.remove(Family::Names, &name_key(source.parent, source.name))?;
            tx.put(
                Family::Names,
                name_key(target.parent, target.name),
                source.id.to_le_bytes().to_vec(),
            )?;
            new.parent = target.parent;
            new.name = target.name.to_owned();
            new.stat.revision = revision;
            new.times.ctime = tx.now;
            save_object(tx, &new)?;
            touch(tx, source.parent)?;
            if source.parent != target.parent {
                touch(tx, target.parent)?;
            }
            Ok(())
        })
    }
}
