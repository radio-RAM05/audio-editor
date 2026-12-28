# Audio Editor

Application desktop Python pour retoucher, éditer et écouter des fichiers audio avec Tkinter, NumPy, SciPy, libsndfile et pygame-ce/SDL. L’interface est inspirée d’Audacity.

## Fonctions

- Affichage **mono-piste par défaut**, avec option **Vue multipiste**.
- Liste des pistes, formes d’onde et timeline.
- Sélection d’une plage audio en glissant la souris sur la forme d’onde.
- **Couper**, **Copier**, **Coller** et **Supprimer** la sélection avec un presse-papiers audio interne.
- Import de plusieurs fichiers audio, sélection de piste, mise en sourdine et suppression de pistes.
- Pistes mono, stéréo ou multicanal.
- Lecture audio **Lecture / Pause / Stop**, avec reprise et barre de progression.
- **Matching vocal** : la première piste importée sert de référence et la piste sélectionnée est transformée avec réduction de bruit, correspondance spectrale et alignement du niveau pour approximer un enregistrement studio.
- Réduction de bruit par soustraction spectrale sur la piste sélectionnée.
- Égalisation automatique qui corrige la pente spectrale vers un équilibre de type bruit rose.
- Normalisation de crête à -1 dBFS par défaut.
- Réinitialisation de la piste sélectionnée.
- Mixage des pistes actives avec resampling automatique si leurs fréquences d’échantillonnage diffèrent.
- Export en WAV PCM 24 bits, FLAC PCM 24 bits, OGG Vorbis ou MP3 (MPEG Layer III).

En mode mono-piste, **Lecture** et **Exporter** portent sur la piste sélectionnée. En mode multipiste, ils portent sur le mix des pistes actives. Le collage insère l’audio au début de la sélection, ou à la fin de la piste si aucune sélection n’est active. La lecture prend en charge les formats reconnus par libsndfile, notamment WAV, FLAC, OGG et MP3. Le mixage est mono si toutes les pistes actives sont mono, stéréo sinon. Le matching vocal approxime le profil spectral et le niveau de la référence ; il ne supprime pas entièrement la réverbération ou le bruit extérieur.

## Installation

Python 3.10 ou plus récent est requis. Tkinter doit être disponible : il est inclus avec Python sur Windows et macOS. Sous Linux, installez le paquet `python3-tk` de votre distribution si nécessaire. La lecture audio utilise pygame-ce/SDL.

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
3. Pour le matching vocal, importez d’abord la voix de référence, puis la seconde voix et sélectionnez cette seconde piste.
4. Cliquez sur **Matcher la deuxième voix au profil studio**.
5. Par défaut, seule la piste sélectionnée est affichée. Cochez **Vue multipiste** pour afficher toutes les pistes.
6. Glissez la souris sur la forme d’onde pour sélectionner une plage audio.
7. Utilisez **Couper**, **Copier**, **Coller** ou **Supprimer** pour modifier la piste sélectionnée.
8. Utilisez **Lecture**, **Pause** et **Stop** pour écouter la piste sélectionnée ou le mix multipiste.
9. Appliquez **Réduire le bruit**, **Égalisation auto**, **Normaliser** ou **Réinitialiser la piste**.
10. Utilisez **Muet / Activer** ou **Retirer** pour gérer les pistes, puis **Exporter la piste…** ou **Exporter le mix…** selon le mode actif.

## Développement

```bash
pip install -e '.[dev]'
pytest
```
