# Audio Editor

Application desktop Python pour ouvrir des fichiers audio, consulter leurs informations et en enregistrer une copie.

## Installation

Python 3.10 ou plus récent est requis.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
audio-editor
```

Sous Windows, activez l’environnement avec `.venv\Scripts\activate`.

## Utilisation

Lancez `audio-editor` ou `python -m audio_editor`, cliquez sur **Ouvrir…**, puis choisissez un fichier pris en charge par libsndfile. Le bouton **Enregistrer une copie…** permet d’enregistrer l’audio chargé au format WAV, FLAC ou OGG.
