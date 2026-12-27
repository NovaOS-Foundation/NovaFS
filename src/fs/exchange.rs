// SPDX-License-Identifier: MPL-2.0
//! Échange des noms de deux objets d'un même répertoire.
use super::*;

impl<D: Device> Engine<D> {
    /// Donner à chacun le nom de l'autre, en une seule génération : une coupure laisse
    /// les deux noms d'avant ou les deux d'après. Le contenu, les numéros et la
    /// profondeur ne changent pas, un répertoire peut donc être échangé entier.
    /// L'autorité sur les objets appartient au service appelant.
    pub fn exchange(&mut self, parent: u64, one: &str, other: &str) -> Result<()> {
        if self.atime_policy().is_none() || one == other || !valid_name(one) || !valid_name(other) {
            return Err(Error::Invalid("échange de deux noms P9 distincts"));
        }
        self.transact(false, |tx| {
            if by_id(tx, parent)?.stat.kind != Kind::Directory {
                return Err(Error::NotDirectory);
            }
            let revision = generation(tx)?;
            let keys = [name_key(parent, one), name_key(parent, other)];
            let mut objects = Vec::with_capacity(2);
            for key in &keys {
                let id = number(&get(tx, Family::Names, key)?.ok_or(Error::NotFound)?)?;
                objects.push(live(tx, id)?);
            }
            for (mut obj, (key, name)) in objects.into_iter().zip([(&keys[1], other), (&keys[0], one)]) {
                tx.put(Family::Names, key.clone(), obj.stat.id.to_le_bytes().to_vec())?;
                obj.name = name.to_owned();
                obj.stat.revision = revision;
                obj.times.ctime = tx.now;
                save_object(tx, &obj)?;
            }
            touch(tx, parent)
        })
    }
}
