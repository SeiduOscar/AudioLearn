import argparse
import os
import sys
from utils import extract_text_from_file, chunk_text
import pyttsx3


def list_voices(engine):
    voices = engine.getProperty('voices')
    for i, v in enumerate(voices):
        print(f"{i}: {v.name} ({v.id})")


def speak_text(text, rate=150, volume=1.0, voice_index=None, save_path=None):
    engine = pyttsx3.init()
    engine.setProperty('rate', rate)
    engine.setProperty('volume', volume)
    voices = engine.getProperty('voices')
    if voice_index is not None and 0 <= voice_index < len(voices):
        engine.setProperty('voice', voices[voice_index].id)

    if save_path:
        # Save the whole text to a file (pyttsx3 supports save_to_file)
        engine.save_to_file(text, save_path)
        engine.runAndWait()
        print(f"Saved audio to: {save_path}")
        return

    # Speak in chunks to avoid overloading the engine for very large texts
    for chunk in chunk_text(text, max_chars=4000):
        engine.say(chunk)
    engine.runAndWait()


def main():
    parser = argparse.ArgumentParser(description='Read-aloud app for PDF/PPTX/DOCX/TXT files')
    parser.add_argument('path', nargs='+', help='File or folder path(s) to read')
    parser.add_argument('--rate', type=int, default=150, help='Speech rate (default 150)')
    parser.add_argument('--volume', type=float, default=1.0, help='Volume 0.0-1.0 (default 1.0)')
    parser.add_argument('--voice', type=int, help='Voice index (use --list-voices to show indices)')
    parser.add_argument('--list-voices', action='store_true', help='List available voices and exit')
    parser.add_argument('--edge', action='store_true', help='Use neural Edge TTS (edge-tts) to produce audio')
    parser.add_argument('--save-audio', help='Save spoken audio to a file (mp3/wav supported by engine)')
    parser.add_argument('--recursive', action='store_true', help='If a folder path is provided, walk recursively')

    args = parser.parse_args()

    engine = pyttsx3.init()
    if args.list_voices:
        list_voices(engine)
        return

    paths = []
    for p in args.path:
        if os.path.isdir(p):
            if args.recursive:
                for root, _, files in os.walk(p):
                    for f in files:
                        paths.append(os.path.join(root, f))
            else:
                for f in os.listdir(p):
                    paths.append(os.path.join(p, f))
        else:
            paths.append(p)

    for file_path in paths:
        if not os.path.isfile(file_path):
            print(f"Skipping (not a file): {file_path}")
            continue

        print(f"Processing: {file_path}")
        try:
            text = extract_text_from_file(file_path)
        except Exception as e:
            print(f"Failed to extract text from {file_path}: {e}")
            continue

        if not text or text.strip() == '':
            print(f"No text found in {file_path}")
            continue

        base_out = None
        use_edge = args.edge
        if args.save_audio:
            # If multiple input files, append basename to save path if directory given
            out = args.save_audio
            if os.path.isdir(out):
                base = os.path.splitext(os.path.basename(file_path))[0]
                # default to .mp3
                out = os.path.join(out, base + '.mp3')
            base_out = out

        # If edge is requested, use edge-tts to save audio (if save requested) or create temp file and open
        if use_edge:
            try:
                from utils import save_audio_edge
            except Exception:
                print('edge-tts helper not available. Make sure edge-tts is installed.')
                continue

            if base_out:
                try:
                    save_audio_edge(text, base_out)
                except Exception as e:
                    print(f'edge-tts failed for {file_path}: {e}')
                continue
            else:
                # create a temp file and open with default player
                import tempfile
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                tmp.close()
                try:
                    save_audio_edge(text, tmp.name)
                    print(f'Audio saved to temp file: {tmp.name}. Opening...')
                    try:
                        os.startfile(tmp.name)
                    except Exception:
                        print('Could not open temp audio automatically. Play the file manually:', tmp.name)
                except Exception as e:
                    print(f'edge-tts failed for {file_path}: {e}')
                continue

        speak_text(text, rate=args.rate, volume=args.volume, voice_index=args.voice, save_path=base_out)


if __name__ == '__main__':
    main()
