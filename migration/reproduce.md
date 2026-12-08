# Reproduction hors ligne / Offline reproduction

## Environnement / Environment

Utiliser un clone complet vérifié, Python 3.12 ou ultérieur, Git SHA-1, Rust 1.99.1 installé comme chaîne stable, les quatre cibles ci-dessous, le SDK Darwin et Rosetta. Préparer séparément le cache Cargo. Respecter les deux fichiers de verrouillage et les versions historiques P8 pour l’échange. Les commandes refusent les dépendances absentes. Utiliser des dossiers neufs dans OS-build et conserver au moins 30 Gio libres. Le vérificateur attend un arbre propre, sans module Rust ou configuration locale supplémentaire. Le SHA du dépôt doit provenir d’une référence de confiance.

Use a verified full checkout, Python 3.12+, SHA-1 Git, installed stable Rust 1.99.1 with the four targets below, Darwin SDK and Rosetta. Supply Cargo cache inputs separately, including the historical P8 lock for exchange. Missing packages fail offline. Use fresh external OS-build paths and maintain 30 GiB free. The verifier expects clean sources without additional modules or local configuration. Authenticate the repository revision independently.

## Dépôt seul / Standalone

Depuis la racine du clone, définir BUILD sur un répertoire externe existant et vide. Sur cible nue, lancer Cargo depuis la racine pour conserver les options logicielles. Aucune image amorçable requise.

From the clone root, set BUILD to an empty existing external directory. Launch bare builds at the root to retain software backend selection. No boot image needed.

```sh
set -eu
: "${BUILD:?absolute external OS-build directory required}"
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 CARGO_TARGET_DIR="$BUILD/target"
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
python3 -B migration/verify.py
for t in aarch64-apple-darwin x86_64-apple-darwin
do
  NOVAFS_TARGET="$t" ./lab/run build --offline --bins
  NOVAFS_TARGET="$t" ./lab/run test --offline --tests --no-run
done
for t in aarch64-unknown-none-softfloat x86_64-unknown-none
do
  rustup run stable cargo build --locked --offline --release --lib --target "$t"
done
python3 -B migration/check.py "$PWD" "$BUILD/check"
```

[check.py](check.py) rejoue les 14 témoins et quatre échanges du rapport. Il appelle le scénario historique avec le P8 projeté `8cb656c771884a11ac69729eefa0fd3d79ba2998`, correspondant à `f2742e1f7621eb4b732e81bd472a7156b1f48ecf` dans OS. Les secrets éphémères du test varient. Comparer les résultats logiques des images.

The check script runs the 14 cases and four exchanges using the projected historical P8 writer and reader above. Compare logical outcomes because fixture keys are ephemeral. The old script’s original Git ID resolves in OS.

## Intégration de laboratoire / Lab integration

Définir OS_SRC sur un dépôt NovaOS complet contenant `84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76`. Les scripts lisent ses objets Git et ignorent les modifications de sa copie de travail. Aucune écriture dans OS. Les commandes ci-dessous sont indépendantes de la construction autonome. Les deux dernières permettent de reproduire la projection uniquement si une nouvelle vérification historique est nécessaire.

Set OS_SRC to a full NovaOS repository containing the pinned revision. These commands read Git objects, independent of local edits. No OS writes. The final two commands are optional historical verification.

```sh
: "${OS_SRC:?full local NovaOS repository required}"
python3 -B migration/verify.py "$OS_SRC"
python3 -B migration/stage.py "$OS_SRC" "$PWD" "$BUILD/integration"
python3 -B migration/compare.py "$OS_SRC" "$PWD" "$BUILD/comparison"
python3 -B migration/project.py "$OS_SRC" "$BUILD/projection" "$BUILD/history.json"
cmp migration/history.json "$BUILD/history.json"
```

[stage.py](stage.py) assemble quatre imports Git à côté du moteur. Utiliser cette disposition pour les tests qui incluent directement des modules NovaOS et l’exemple de rejeu. [compare.py](compare.py) exporte les sous-arbres nécessaires au service, reproduit les options de liaison du constructeur, compare les graphes, les tailles, les empreintes et les octets. Les chemins de débogage et les outils peuvent changer le résultat entre hôtes. Comparer chaque paire sur le même hôte. Les durées et avertissements ne sont pas des critères d’identité. [project.py](project.py) crée uniquement un dépôt de contrôle neuf. Le reconstruire depuis les objets restaurés vérifie aussi la correspondance des anciens chemins.

Stage the four Git imports alongside the engine for tests that include adapter modules and the replay example. The comparison exports the service inputs and reproduces linker options, comparing dependency graphs, lengths, digests and bytes. Paths and tool versions can affect output across machines. Compare pairs on one host. Durations and warnings are diagnostic. Projection creates only a fresh control repository. Running it from recovered objects also verifies historical path selection.

Conserver les JSON et écarts utiles, puis retirer uniquement les répertoires temporaires créés pour ces contrôles. Keep the JSON results and meaningful differences, then retire only the scratch directories created for these checks.

## Comparaison entre chemins / Cross-directory comparison

Pour comparer les bibliothèques nues par défaut entre répertoires, utiliser une seconde copie complète vérifiée à un autre chemin. La recette conserve les options de cible. Elle ajoute deux substitutions de préfixe à la seule invocation finale de rustc. [Mesures initiales](checkout.json) · [Résultats normalisés](normalized.json).

To compare default bare libraries at distinct paths, supply a second verified full checkout. The [recipe](normalize.py) keeps target options and adds two path mappings only to the final rustc invocation. Compare within each target and flag set.

```sh
: "${SECOND_FS:?second complete NovaFS checkout at a different path}"
python3 -B migration/normalize.py "$OS_SRC" "$PWD" "$SECOND_FS" "$BUILD/normalized"
```
