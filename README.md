# Audio Editor

Application desktop Python pour retoucher, éditer, écouter et enregistrer des fichiers audio avec Tkinter, NumPy, SciPy, libsndfile, pygame-ce/SDL, sounddevice/PortAudio et lameenc. L’interface est inspirée d’Audacity.

## Fonctions

- Interface sombre inspirée d’**Audacity 4.0** : menu supérieur, onglets Accueil/Projet, transport, panneau Pistes, timeline et échelle de volume verticale.
- Affichage **mono-piste par défaut**, avec option **Vue multipiste**.
- Liste des pistes, formes d’onde et timeline.
- Sélection d’une plage audio en glissant la souris sur la forme d’onde.
- **Couper**, **Copier**, **Coller** et **Supprimer** la sélection avec un presse-papiers audio interne.
- Import de plusieurs fichiers audio, sélection de piste, mise en sourdine et suppression de pistes.
- Pistes mono, stéréo ou multicanal.
- Lecture audio avec boutons **icônes Lecture / Pause / Stop / Enregistrer** et infobulles ; le bouton **Stop** arrête aussi bien la lecture que l’enregistrement.
- **VU-mètres numériques stéréo** dans le transport et **VU-mètres analogiques à aiguilles L/R uniquement dans Glu-Comp**, indiquant la **réduction de gain de la compression** en dB.
- **Onglet Périphériques audio** pour sélectionner la sortie et l’entrée des cartes Tascam US-1x2, US-2x2, US-1x2HR et US-2x2HR.
- **Périphériques audio système par défaut au démarrage sous Windows**, avec possibilité de basculer manuellement sur une carte Tascam.
- **Enregistrement** depuis la carte Tascam sélectionnée, avec **slider horizontal de gain d’enregistrement** (−30 à +30 dB) sous le VU-mètre, ajouté comme nouvelle piste audio.
- Bouton dédié **Charger la piste de référence…** pour le matching vocal.
- **Matching vocal** avec réduction de bruit, correspondance de l’enveloppe spectrale, compression de la dynamique et normalisation du niveau.
- Réduction de bruit par soustraction spectrale sur la piste sélectionnée.
- Égalisation automatique qui corrige la pente spectrale vers un équilibre de type bruit rose.
- Normalisation de crête à -1 dBFS par défaut.
- Réinitialisation de la piste sélectionnée.
- **Glu-Comp** (compresseur de bus inspiré de SSL) avec potentiomètres rotatifs pour le seuil, le ratio, l’attaque et le release, applicable à la lecture et à l’export, dans un panneau vintage crème avec boutons laiton, pointeurs rouge foncé et LED d’activation.
- Mixage des pistes actives avec resampling automatique si leurs fréquences d’échantillonnage diffèrent.
- Export WAV PCM 24 bits, FLAC PCM 24 bits, OGG Vorbis et **MP3 256 kbit/s stéréo**.

En mode mono-piste, **Lecture** et **Exporter** portent sur la piste sélectionnée. En mode multipiste, ils portent sur le mix des pistes actives. Le collage insère l’audio au début de la sélection, ou à la fin de la piste si aucune sélection n’est active. La lecture prend en charge les formats reconnus par libsndfile, notamment WAV, FLAC, OGG et MP3. Le mixage est mono si toutes les pistes actives sont mono, stéréo sinon. Le matching vocal approxime le profil spectral, la dynamique et le niveau de la référence ; il ne supprime pas entièrement la réverbération ou le bruit extérieur. L’export MP3 est resamplé vers 44,1 ou 48 kHz pour garantir du 256 kbit/s stéréo.

## Installation

Python 3.10 ou plus récent est requis. Tkinter doit être disponible : il est inclus avec Python sur Windows et macOS. Sous Linux, installez le paquet `python3-tk` de votre distribution si nécessaire. La lecture audio utilise pygame-ce/SDL. Sous Windows, en cas d’erreur WASAPI, l’application essaie automatiquement DirectSound puis WinMM.

Pour utiliser les cartes Tascam, installez les **pilotes Tascam ASIO/WASAPI** correspondant à votre modèle. Sous Windows, le wheel `sounddevice` embarque PortAudio et le support ASIO. Sous Linux, installez également `libportaudio2`.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
audio-editor
```

Sous Windows, activez l’environnement avec `.venv\Scripts\activate`.

## Utilisation

1. Lancez `audio-editor` ou `python -m audio_editor`.
2. Dans l’onglet **Périphériques**, cliquez sur **Actualiser les périphériques**, puis sélectionnez la carte Tascam en **Sortie** et en **Entrée**.
3. Réglez le **Gain enregistrement** avec le slider sous le VU-mètre, cliquez sur l’icône **Enregistrer** pour capturer la voix, puis sur **Stop** pour ajouter la prise gainée comme nouvelle piste.
4. Pour le matching vocal, cliquez sur **Charger la piste de référence…** et choisissez la voix de référence.
5. Importez la seconde voix avec **Importer un fichier…**, puis sélectionnez cette piste.
6. Cliquez sur **Matcher la deuxième voix au profil studio**.
7. Dans l’onglet **Glu-Comp**, activez le compresseur, réglez les potentiomètres rotatifs **Seuil**, **Ratio**, **Attack** et **Release**, et observez la réduction de gain sur les VU-mètres à aiguilles **Compression L/R**.
8. Par défaut, seule la piste sélectionnée est affichée. Cochez **Vue multipiste** pour afficher toutes les pistes.
9. Glissez la souris sur la forme d’onde pour sélectionner une plage audio, puis utilisez **Couper**, **Copier**, **Coller** ou **Supprimer**.
10. Utilisez les icônes avec leurs labels **Lecture**, **Pause** et **Stop** pour écouter la piste sélectionnée ou le mix multipiste ; les VU-mètres numériques sont dans le transport et les VU-mètres à aiguilles de **Glu-Comp** indiquent la réduction de gain.
11. Appliquez **Réduire le bruit**, **Égalisation auto**, **Normaliser** ou **Réinitialiser la piste**.
12. Utilisez **Muet / Activer** ou **Supprimer** pour gérer les pistes, puis **Exporter la piste…** ou **Exporter le mix…** selon le mode actif. Les exports MP3 sont en 256 kbit/s stéréo.

## Développement

```bash
pip install -e '.[dev]'
pytest
```
