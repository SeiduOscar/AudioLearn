# Note Read Aloud

Simple Python CLI app to read aloud documents: PDF, PPTX, DOCX, TXT using the local TTS engine.

Requirements

- Python 3.8+ on Windows
- Install dependencies from `requirements.txt`

Installation (PowerShell):

```powershell
cd 'C:\Users\seidu\Desktop\Note_Read_Aloud'
python -m pip install -r requirements.txt
```

Usage

- List available voices:

```powershell
python app.py --list-voices
```

- Read a single file aloud:

```powershell
python app.py 'C:\path\to\file.pdf'
```

- Read all files in a folder (not recursive):

```powershell
python app.py 'C:\path\to\folder'
```

- Read all files in a folder recursively:

```powershell
python app.py 'C:\path\to\folder' --recursive
```

- Save spoken audio to file (pass path or directory):

```powershell
python app.py 'C:\docs\file.docx' --save-audio 'C:\output\file.mp3'
# or save into a folder (filename derived from input basename)
python app.py 'C:\docs' --recursive --save-audio 'C:\output_folder'
```

Options

- `--rate`: speech rate (default 150)
- `--volume`: 0.0-1.0 (default 1.0)
- `--voice`: voice index to select after checking `--list-voices`

Edge neural voices (recommended quick win)

- Install `edge-tts` (already included in `requirements.txt`).
- CLI: add `--edge` to use Edge neural voices (saves/plays mp3 via edge-tts).
  - Example: `python app.py file.pdf --edge --save-audio out.mp3`
- GUI: check `Use Neural (edge-tts)` to enable.

Internal playback (GUI)

- The GUI attempts to play Edge-TTS output internally using `python-vlc` so pause/resume/stop work.
- This requires VLC media player to be installed on your system and `python-vlc` in the environment.
- Install VLC from https://www.videolan.org/ and then install Python binding:

```powershell
pip install python-vlc
```

If `python-vlc` is not available the GUI will fall back to opening the saved MP3 in the system default player.

Notes

- On Windows the default SAPI voices are used by `pyttsx3`.
- If you need higher-quality cloud voices or MP3 output, consider using `gTTS`, `Edge TTS`, or other services; those require network access and additional code.
