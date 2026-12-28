# Audio Editor

Application desktop Python pour retoucher des fichiers audio avec Tkinter, NumPy, SciPy et libsndfile. L’interface multi-pistes est inspirée d’Audacity.

## Fonctions

- Interface multi-pistes avec liste des pistes, formes d’onde et timeline.
- Import de plusieurs fichiers audio, sélection, mise en sourdine et suppression de pistes.
- Pistes mono, stéréo ou multicanal.
- Réduction de bruit par soustraction spectrale sur la piste sélectionnée.
- Égalisation automatique qui corrige la pente spectrale vers un équilibre de type bruit rose.
- Normalisation de crête à -1 dBFS par défaut.
- Réinitialisation de la piste sélectionnée.
- Mixage des pistes actives avec resampling automatique si leurs fréquences d’échantillonnage diffèrent.
- Export du mixage en WAV PCM 24 bits, FLAC PCM 24 bits, OGG Vorbis ou MP3 (MPEG Layer III).

La lecture prend en charge les formats reconnus par libsndfile, notamment WAV, FLAC, OGG et MP3. Le mixage est mono si toutes les pistes actives sont mono, stéréo sinon.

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
2. Cliquez sur **Importer un fichier…** pour ajouter une piste. Répétez l’opération pour créer un projet multipiste.
3. Sélectionnez une piste dans la liste pour la retravailler.
4. Utilisez **Muet / Activer** pour inclure ou exclure une piste du mixage, ou **Retirer** pour la supprimer.
5. Appliquez **Réduire le bruit**, **Égalisation auto**, **Normaliser** ou **Réinitialiser la piste**.
6. Cliquez sur **Exporter le mix…** pour enregistrer les pistes actives au format WAV, FLAC, OGG ou MP3.

## Développement

```bash
pip install -e '.[dev]'
pytest
```
