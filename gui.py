import threading
import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox
import pyttsx3
from utils import extract_text_from_file, chunk_text


class ReadAloudGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Note Read Aloud')
        self.geometry('700x420')

        self.files = []
        self.save_dir = None

        self._build_ui()

    def _build_ui(self):
        frame = tk.Frame(self)
        frame.pack(fill='both', expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(frame)
        btn_frame.pack(fill='x')

        tk.Button(btn_frame, text='Add Files', command=self.add_files).pack(side='left')
        tk.Button(btn_frame, text='Add Folder', command=self.add_folder).pack(side='left')
        tk.Button(btn_frame, text='Clear', command=self.clear_files).pack(side='left')
        tk.Button(btn_frame, text='Remove Selected', command=self.remove_selected).pack(side='left')

        list_frame = tk.Frame(frame)
        list_frame.pack(fill='both', expand=True, pady=(8, 0))

        self.listbox = tk.Listbox(list_frame, selectmode='extended')
        self.listbox.pack(side='left', fill='both', expand=True)
        scrollbar = tk.Scrollbar(list_frame, command=self.listbox.yview)
        scrollbar.pack(side='right', fill='y')
        self.listbox.config(yscrollcommand=scrollbar.set)

        opts_frame = tk.Frame(frame)
        opts_frame.pack(fill='x', pady=(8, 0))

        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        self.voice_var = tk.StringVar(value='0')
        tk.Label(opts_frame, text='Voice:').pack(side='left')
        self.voice_menu = tk.OptionMenu(opts_frame, self.voice_var, *[str(i) + ': ' + v.name for i, v in enumerate(voices)])
        self.voice_menu.pack(side='left')

        tk.Label(opts_frame, text='Rate:').pack(side='left', padx=(8, 0))
        self.rate_scale = tk.Scale(opts_frame, from_=80, to=300, orient='horizontal')
        self.rate_scale.set(150)
        self.rate_scale.pack(side='left')

        tk.Label(opts_frame, text='Volume:').pack(side='left', padx=(8, 0))
        self.volume_scale = tk.Scale(opts_frame, from_=0, to=100, orient='horizontal')
        self.volume_scale.set(100)
        self.volume_scale.pack(side='left')

        save_frame = tk.Frame(frame)
        save_frame.pack(fill='x', pady=(8, 0))
        self.save_var = tk.BooleanVar(value=False)
        tk.Checkbutton(save_frame, text='Save audio to files', variable=self.save_var, command=self.choose_save_dir).pack(side='left')
        self.edge_var = tk.BooleanVar(value=False)
        tk.Checkbutton(save_frame, text='Use Neural (edge-tts)', variable=self.edge_var).pack(side='left', padx=(8,0))
        self.save_label = tk.Label(save_frame, text='')
        self.save_label.pack(side='left', padx=(8, 0))
        self.force_edge_var = tk.BooleanVar(value=False)
        tk.Checkbutton(save_frame, text='Force Edge Playback', variable=self.force_edge_var).pack(side='left', padx=(8,0))


        action_frame = tk.Frame(frame)
        action_frame.pack(fill='x', pady=(12, 0))
        tk.Button(action_frame, text='Read Aloud', command=self.start_read).pack(side='left')
        tk.Button(action_frame, text='Pause/Resume', command=self.toggle_pause).pack(side='left', padx=(8, 0))
        tk.Button(action_frame, text='Stop', command=self.stop_read).pack(side='left', padx=(8, 0))

        self.status = tk.Label(self, text='Ready', anchor='w')
        self.status.pack(fill='x', padx=10, pady=(6, 10))

        self._stop_flag = threading.Event()
        self._pause_flag = threading.Event()
        self._engine = None
        self._vlc_player = None
        self._vlc_paused = False

        # Logging area
        log_frame = tk.Frame(self)
        log_frame.pack(fill='both', expand=False, padx=10, pady=(0,10))
        tk.Label(log_frame, text='Log:').pack(anchor='w')
        self.log_text = tk.Text(log_frame, height=6)
        self.log_text.pack(fill='both', expand=True)
        self.log_text.config(state='disabled')

    def _log(self, msg: str):
        try:
            self.log_text.config(state='normal')
            self.log_text.insert('end', msg + '\n')
            self.log_text.see('end')
            self.log_text.config(state='disabled')
        except Exception:
            pass
        try:
            print(msg)
        except Exception:
            pass

    def choose_save_dir(self):
        if self.save_var.get():
            d = filedialog.askdirectory(title='Select folder to save audio')
            if d:
                self.save_dir = d
                self.save_label.config(text=self.save_dir)
            else:
                # user cancelled, uncheck
                self.save_var.set(False)
        else:
            self.save_dir = None
            self.save_label.config(text='')
    def add_files(self):
        paths = filedialog.askopenfilenames(title='Select files', filetypes=[('Documents', '*.pdf *.pptx *.docx *.txt'), ('All files', '*.*')])
        for p in paths:
            if p not in self.files:
                self.files.append(p)
                self.listbox.insert('end', p)

    def add_folder(self):
        d = filedialog.askdirectory(title='Select folder')
        if d:
            for root, _, files in os.walk(d):
                for f in files:
                    path = os.path.join(root, f)
                    if path not in self.files:
                        self.files.append(path)
                        self.listbox.insert('end', path)

    def clear_files(self):
        self.files = []
        self.listbox.delete(0, 'end')

    def remove_selected(self):
        sel = list(self.listbox.curselection())
        for index in reversed(sel):
            self.listbox.delete(index)
            try:
                del self.files[index]
            except Exception:
                pass

    def start_read(self):
        if not self.files:
            messagebox.showinfo('No files', 'Please add files to read.')
            return
        self._stop_flag.clear()
        self._pause_flag.clear()
        t = threading.Thread(target=self._read_worker, daemon=True)
        t.start()

    def stop_read(self):
        self._stop_flag.set()
        # clear pause so worker can exit promptly
        self._pause_flag.clear()
        # attempt to stop the engine if running
        try:
            if self._engine:
                self._engine.stop()
        except Exception:
            pass
        # stop vlc player if running
        try:
            if self._vlc_player:
                try:
                    self._vlc_player.stop()
                except Exception:
                    pass
                self._vlc_player = None
                self._vlc_paused = False
        except Exception:
            pass

    def toggle_pause(self):
        # If VLC player is active, toggle its pause (it manages its own state)
        try:
            if self._vlc_player:
                try:
                    self._vlc_player.pause()
                    # flip paused flag
                    self._vlc_paused = not self._vlc_paused
                    self._set_status('Paused' if self._vlc_paused else 'Resuming')
                    return
                except Exception:
                    pass
        except Exception:
            pass

        if self._pause_flag.is_set():
            self._pause_flag.clear()
            self._set_status('Resuming')
        else:
            self._pause_flag.set()
            self._set_status('Paused')

    def _read_worker(self):
        self._set_status('Starting...')
        voice_index = None
        try:
            voice_index = int(self.voice_var.get().split(':', 1)[0])
        except Exception:
            voice_index = None

        rate = self.rate_scale.get()
        volume = self.volume_scale.get() / 100.0

        engine = pyttsx3.init()
        self._engine = engine

        for file_path in list(self.files):
            if self._stop_flag.is_set():
                break
            self._set_status(f'Processing: {file_path}')
            try:
                text = extract_text_from_file(file_path)
            except Exception as e:
                self._set_status(f'Error reading {file_path}: {e}')
                continue

            if not text or not text.strip():
                self._set_status(f'No text found in {file_path}')
                continue

            save_path = None
            if self.save_var.get() and self.save_dir:
                base = os.path.splitext(os.path.basename(file_path))[0]
                save_path = os.path.join(self.save_dir, base + '.mp3')

            # If edge-tts is requested, use that for saving or playing
            if self.edge_var.get():
                try:
                    from utils import save_audio_edge
                except Exception:
                    self._set_status('edge-tts not available. Install edge-tts package.')
                    print('DEBUG: edge-tts import failed in GUI; edge-tts package may be missing')
                    continue

                if save_path and not self.force_edge_var.get():
                    try:
                        self._set_status(f'Calling edge-tts to save: {save_path}')
                        self._log(f'edge-tts saving to {save_path} for file {file_path}')
                        save_audio_edge(text, save_path)
                        self._set_status(f'Saved (edge): {save_path}')
                        self._log(f'edge-tts saved successfully to {save_path}')
                    except Exception as e:
                        self._set_status(f'edge-tts save failed: {e}')
                        self._log(f'edge-tts save failed for {file_path}: {e}')
                    continue
                else:
                    # save to temp file and open with default player
                    import tempfile
                    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                    tmp.close()
                    try:
                        self._set_status(f'Calling edge-tts to save temp file: {tmp.name}')
                        self._log(f'edge-tts saving temp file {tmp.name} for {file_path}')
                        save_audio_edge(text, tmp.name)
                        self._set_status(f'Saved temp audio: {tmp.name} (opening)')
                        self._log(f'edge-tts saved temp file {tmp.name}')
                        # If force_edge_var is set, play internally regardless
                        if self.force_edge_var.get():
                            try:
                                import vlc
                                # stop previous player if running
                                if self._vlc_player:
                                    try:
                                        self._vlc_player.stop()
                                    except Exception:
                                        pass
                                instance = vlc.Instance()
                                player = instance.media_player_new()
                                media = instance.media_new(tmp.name)
                                player.set_media(media)
                                player.play()
                                self._vlc_player = player
                                self._vlc_paused = False
                                self._set_status('Playing (edge-tts)')
                                self._log('Playing with internal VLC player')
                            except Exception as e:
                                self._log(f'python-vlc not available or failed: {e}; falling back to system player')
                                try:
                                    os.startfile(tmp.name)
                                except Exception:
                                    self._set_status(f'Unable to open file automatically. Play: {tmp.name}')
                                    self._log(f'failed to open temp audio automatically: {tmp.name}')
                        else:
                            try:
                                os.startfile(tmp.name)
                            except Exception:
                                self._set_status(f'Unable to open file automatically. Play: {tmp.name}')
                                self._log(f'failed to open temp audio automatically: {tmp.name}')
                    except Exception as e:
                        self._set_status(f'edge-tts failed: {e}')
                        self._log(f'edge-tts failed for {file_path}: {e}')
                    continue

            # speak live in chunks
            engine.setProperty('rate', rate)
            engine.setProperty('volume', volume)
            voices = engine.getProperty('voices')
            if voice_index is not None and 0 <= voice_index < len(voices):
                engine.setProperty('voice', voices[voice_index].id)

            for chunk in chunk_text(text, max_chars=4000):
                # pause handling: wait while paused, but allow stop
                while self._pause_flag.is_set():
                    if self._stop_flag.is_set():
                        try:
                            engine.stop()
                        except Exception:
                            pass
                        break
                    time.sleep(0.2)
                if self._stop_flag.is_set():
                    try:
                        engine.stop()
                    except Exception:
                        pass
                    break
                engine.say(chunk)
                engine.runAndWait()

        # clear engine ref and report status
        self._engine = None
        if self._stop_flag.is_set():
            self._set_status('Stopped')
        else:
            self._set_status('Done')

    def _set_status(self, text):
        def setit():
            self.status.config(text=text)
        self.after(0, setit)


def main():
    app = ReadAloudGUI()
    app.mainloop()


if __name__ == '__main__':
    main()
