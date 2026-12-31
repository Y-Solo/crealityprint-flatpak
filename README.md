# CrealityPrint Flatpak — dépôt personnel, mis à jour depuis les releases officielles

Ce dépôt empaquette l'AppImage officielle Linux x86_64 de **Creality Print**
en Flatpak et la publie comme dépôt Flatpak personnel sur GitHub Pages.

## Pourquoi ce dépôt existe

Creality publie bien des builds Linux sur son dépôt GitHub
[`CrealityOfficial/CrealityPrint`](https://github.com/CrealityOfficial/CrealityPrint)
(une AppImage et parfois un bundle `.flatpak`), mais :

- **Creality n'héberge aucun dépôt Flatpak** : avec l'AppImage ou le bundle
  officiel, il n'y a **aucune mise à jour automatique** via `flatpak update` ;
- le dépôt tiers **FlatPark** (`io.github.crealityofficial.CrealityPrint`)
  fournit de l'auto-update, mais son manifeste, son wrapper et son checksum
  sont contrôlés par un tiers non vérifié, et peuvent changer à tout moment ;
- l'utilisateur voulait une **mise à jour automatique** de Creality Print tout
  en gardant le contrôle de la chaîne de packaging.

Ce dépôt existe donc pour fournir une **alternative auditable et personnelle** :
le Flatpak est construit à partir de l'AppImage officielle de Creality, avec un
workflow GitHub Actions public qui détecte les nouvelles releases, met à jour
l'URL et le SHA-256, construit le paquet, signe le dépôt et le publie. Le code
d'empaquetage est entièrement dans ce dépôt ; aucun binaire n'y est caché ou
précompilé.

Ce dépôt n'est **pas affilié à Creality**, n'est pas officiel, et n'est pas
publié sur Flathub.

## Chaîne de confiance

| Élément | Qui le contrôle / ce qui est vérifié |
|---|---|
| Code de l'application | AppImage téléchargée **uniquement** depuis `github.com/CrealityOfficial/CrealityPrint/releases/...` (URL et SHA-256 épinglés dans le manifeste). |
| Empaquetage Flatpak | Fichiers de ce dépôt (`flatpak/`), construits par GitHub Actions sur les runners GitHub à partir du manifeste. |
| Mise à jour du manifeste | `scripts/update-manifest.py`, exécuté par le workflow planifié, qui lit l'API GitHub de Creality. |
| Signature du dépôt Flatpak | Clé GPG dédiée, **privée uniquement dans les secrets GitHub Actions** ; clé publique dans `creality.flatpakrepo`. Elle ne sert qu'à signer ce dépôt. |
| Hébergement | GitHub Pages de ce dépôt. |
| API GitHub / HTTPS | GitHub. |

Ce que cela **ne garantit pas** :

- Creality ne signe pas GPG l'AppImage : la confiance porte sur le compte
  GitHub officiel `CrealityOfficial` et sur HTTPS ;
- le compte GitHub propriétaire de ce dépôt (et ses secrets Actions)
  contrôle les mises à jour publiées ici ;
- ce dépôt suit les **pré-releases** GitHub (Creality publie ses builds Linux
  finis en pré-release avant de les promouvoir ; c'était déjà le cas de la
  version `8.0.0.7738`). Une release marquée pré-release peut donc arriver
  automatiquement. Pour restreindre aux stables, modifier
  `scripts/update-manifest.py`.

## Permissions du Flatpak

Le manifeste est durci pour un usage **de découpe locale uniquement** :

- **retiré** : réseau (`--share=network`), tous les périphériques
  (`--device=all`), `/media` ;
- **conservé** : `home` (lire les modèles 3D, écrire les G-code), `/run/media`
  (exporter sur clé USB/SD), `xdg-run/gvfs`, socket spacenav, Wayland/X11,
  IPC, `LC_ALL=C.UTF-8`.

Conséquences concrètes : l'application peut lire/modifier tout ton dossier
personnel, mais ne peut **pas** se connecter à Internet, lancer une imprimante
USB/série ni accéder à `/dev` ou `/media`. Vérifiable après installation :

```bash
flatpak info --user --show-permissions io.github.crealityofficial.CrealityPrint
```

## Comment ça marche

- Le Flatpak utilise **extra-data** : les petits fichiers de métadonnées sont
  hébergés ici, et l'AppImage de ~227 Mo est téléchargée par Flatpak depuis la
  release GitHub officielle de Creality au moment de l'installation ou de la
  mise à jour (checksum épinglé dans le manifeste).
- Les fichiers de packaging (`apply_extra.sh`, wrapper, `fonts.conf`, desktop,
  metainfo, icône) sont adaptés du registre MIT de
  [`flatpark/flatpark`](https://github.com/flatpark/flatpark). Voir
  `LICENSE.flatpark`.

## Installation sur la machine

```bash
flatpak remote-add --user --if-not-exists creality \
  https://<owner>.github.io/crealityprint-flatpak/creality.flatpakrepo
flatpak install --user creality io.github.crealityofficial.CrealityPrint
```

Les mises à jour sont ensuite assurées automatiquement par `uupd` de Bluefin
(`flatpak update --user`), comme pour les autres Flatpaks utilisateur.
Mise à jour manuelle :

```bash
flatpak update --user io.github.crealityofficial.CrealityPrint
```

Si une version FlatPark est déjà installée, la désinstaller d'abord :

```bash
flatpak uninstall --user io.github.crealityofficial.CrealityPrint
flatpak remote-delete --user flatpark   # optionnel
```

## Vérifier ce que tu installes

1. Lis le manifeste : `flatpak/io.github.crealityofficial.CrealityPrint.yml`.
   L'URL et le SHA-256 de l'AppImage s'y trouvent dans le bloc
   `BEGIN MANAGED EXTRA-DATA`.
2. Compare ce SHA-256 à celui de l'asset officiel sur l'API GitHub :
   `https://api.github.com/repos/CrealityOfficial/CrealityPrint/releases`.
3. Lis le workflow : `.github/workflows/publish.yml`.
4. Après installation, vérifie les permissions :
   `flatpak info --user --show-permissions io.github.crealityofficial.CrealityPrint`.

## Configuration initiale du dépôt (mainteneur)

1. Générer une clé de signature dédiée (sans phrase de passe) et l'exporter :

   ```bash
   export GNUPGHOME=$(mktemp -d)
   gpg --batch --quick-generate-key "CrealityPrint Flatpak <crealityprint-flatpak@users.noreply.github.com>" ed25519 sign 5y
   KEY_ID=$(gpg --list-secret-keys --with-colons | awk -F: '$1=="sec"{print $5; exit}')
   gpg --armor --export-secret-keys "$KEY_ID" > key.asc
   gh secret set GPG_PRIVATE_KEY < key.asc
   gh secret set GPG_KEY_ID --body "$KEY_ID"
   ```

2. Activer GitHub Pages avec « GitHub Actions » comme source :

   ```bash
   gh api -X POST "repos/$OWNER/$REPO/pages" -f build_type=workflow
   ```

3. Lancer le workflow une première fois (Actions → « Build and publish
   CrealityPrint Flatpak » → Run workflow) ou attendre la planification
   quotidienne.
