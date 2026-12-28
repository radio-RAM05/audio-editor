# Audio Editor

Application desktop Python pour retoucher, éditer et écouter des fichiers audio avec Tkinter, NumPy, SciPy, libsndfile, pygame-ce/SDL et lameenc. L’interface est inspirée d’Audacity.

## Fonctions

- Affichage **mono-piste par défaut**, avec option **Vue multipiste**.
- Liste des pistes, formes d’onde et timeline.
- Sélection d’une plage audio en glissant la souris sur la forme d’onde.
- **Couper**, **Copier**, **Coller** et **Supprimer** la sélection avec un presse-papiers audio interne.
- Import de plusieurs fichiers audio, sélection de piste, mise en sourdine et suppression de pistes.
- Pistes mono, stéréo ou multicanal.
- Lecture audio **Lecture / Pause / Stop**, avec reprise et barre de progression.
- Bouton dédié **Charger la piste de référence…** pour le matching vocal.
- **Matching vocal** avec réduction de bruit, correspondance de l’enveloppe spectrale, compression de la dynamique et normalisation du niveau.
- Réduction de bruit par soustraction spectrale sur la piste sélectionnée.
- Égalisation automatique qui corrige la pente spectrale vers un équilibre de type bruit rose.
- Normalisation de crête à -1 dBFS par défaut.
- Réinitialisation de la piste sélectionnée.
- **Bus compressor SSL** avec potentiomètres rotatifs pour le seuil, le ratio, l’attaque et le release, applicable à la lecture et à l’export.
- Mixage des pistes actives avec resampling automatique si leurs fréquences d’échantillonnage diffèrent.
- Export WAV PCM 24 bits, FLAC PCM 24 bits, OGG Vorbis et **MP3 256 kbit/s stéréo**.

En mode mono-piste, **Lecture** et **Exporter** portent sur la piste sélectionnée. En mode multipiste, ils portent sur le mix des pistes actives. Le collage insère l’audio au début de la sélection, ou à la fin de la piste si aucune sélection n’est active. La lecture prend en charge les formats reconnus par libsndfile, notamment WAV, FLAC, OGG et MP3. Le mixage est mono si toutes les pistes actives sont mono, stéréo sinon. Le matching vocal approxime le profil spectral, la dynamique et le niveau de la référence ; il ne supprime pas entièrement la réverbération ou le bruit extérieur. L’export MP3 est resamplé vers 44,1 ou 48 kHz pour garantir du 256 kbit/s stéréo.

## Installation

Python 3.10 ou plus récent est requis. Tkinter doit être disponible : il est inclus avec Python sur Windows et macOS. Sous Linux, installez le paquet `python3-tk` de votre distribution si nécessaire. La lecture audio utilise pygame-ce/SDL. Sous Windows, en cas d’erreur WASAPI, l’application essaie automatiquement DirectSound puis WinMM.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
audio-editor
```

Sous Windows, activez l’environnement avec `.venv\Scripts\activate`.

## Utilisation

1. Lancez `audio-editor` ou `python -m audio_editor`.
2. Pour le matching vocal, cliquez sur **Charger la piste de référence…** et choisissez la voix de référence.
3. Importez la seconde voix avec **Importer un fichier…**, puis sélectionnez cette piste.
4. Cliquez sur **Matcher la deuxième voix au profil studio**.
5. Dans l’onglet **Bus SSL**, activez le compresseur et réglez les potentiomètres rotatifs **Seuil**, **Ratio**, **Attack** et **Release**.
6. Par défaut, seule la piste sélectionnée est affichée. Cochez **Vue multipiste** pour afficher toutes les pistes.
7. Glissez la souris sur la forme d’onde pour sélectionner une plage audio, puis utilisez **Couper**, **Copier**, **Coller** ou **Supprimer**.
8. Utilisez **Lecture**, **Pause** et **Stop** pour écouter la piste sélectionnée ou le mix multipiste.
9. Appliquez **Réduire le bruit**, **Égalisation auto**, **Normaliser** ou **Réinitialiser la piste**.
10. Utilisez **Muet / Activer** ou **Retirer** pour gérer les pistes, puis **Exporter la piste…** ou **Exporter le mix…** selon le mode actif. Les exports MP3 sont en 256 kbit/s stéréo.

## Développement

```bash
pip install -e '.[dev]'
pytest
```
