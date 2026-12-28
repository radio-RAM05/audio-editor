# Audio Editor

Application desktop Python pour retoucher des fichiers audio avec Tkinter, NumPy, SciPy et libsndfile.

## Fonctions

- Réduction de bruit par soustraction spectrale.
- Égalisation automatique qui corrige la pente spectrale vers un équilibre de type bruit rose.
- Normalisation de crête à -1 dBFS par défaut.
- Enchaînement des retouches et restauration de la version originale.
- Export WAV PCM 24 bits, FLAC PCM 24 bits ou OGG Vorbis.

La lecture prend en charge les formats reconnus par libsndfile, notamment WAV, FLAC, OGG et MP3 selon la version de la bibliothèque.

## Installation

Python 3.10 ou plus récent est requis. Tkinter doit être disponible : il est inclus avec Python sur Windows et macOS. Sous Linux, installez le paquet `python3-tk` de votre distribution si nécessaire.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
audio-editor
```

Sous Windows, activez l’environnement avec `.venv\Scripts\activate`.

## Utilisation

1. Lancez `audio-editor` ou `python -m audio_editor`.
2. Cliquez sur **Ouvrir…** et choisissez un fichier audio.
3. Appliquez **Réduire le bruit**, **Égalisation auto** et/ou **Normaliser**. Les traitements s’enchaînent sur le résultat courant.
4. Cliquez sur **Réinitialiser** pour restaurer le fichier original.
5. Cliquez sur **Exporter…** pour enregistrer le résultat au format WAV, FLAC ou OGG.

## Développement

```bash
pip install -e '.[dev]'
pytest
```
