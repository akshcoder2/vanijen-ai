"""Windows desktop Jarvis starter. Run with py jarvis.py."""
import base64
from array import array
from math import sqrt
import os
from queue import Empty, Queue
from pathlib import Path
from app_paths import APP_HOME, VAANI_CLIPS
from account_client import AccountClient
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from urllib.parse import urlencode
from news import headlines
from camera import open_camera
from voice_activity import EndOfTurn
from avatar import Avatar
import webbrowser

VOICES = {'Vaani': 'sarika_hi_conversation', 'Jansen': 'shubh_enhi_companion'}
APPS = {'notepad': ['notepad.exe'], 'calculator': ['calc.exe'],
        'explorer': ['explorer.exe']}
SETTINGS = {'display': 'ms-settings:display', 'sound': 'ms-settings:sound',
            'accessibility': 'ms-settings:easeofaccess'}


def parse(text):
    action, _, value = text.strip().partition(' ')
    return action.casefold(), value.strip()


def sarvam_key():
    key = os.environ.get('SARVAM_API_KEY', '').strip()
    config = APP_HOME / '.env'
    if not key and config.is_file():
        for line in config.read_text(encoding='utf-8-sig').splitlines():
            name, _, value = line.partition('=')
            if name.strip() == 'SARVAM_API_KEY':
                key = value.strip()
                break
    return key


def speak(role, text):
    import winsound
    from sarvamai import SarvamAI
    key = sarvam_key()
    if not key:
        raise ValueError('No key')
    audio = SarvamAI(api_subscription_key=key).text_to_speech.convert(
        text=text, language_code='hi-IN', model='bulbul:v4-flash',
        speaker=VOICES[role], output_audio_codec='wav')
    winsound.PlaySound(base64.b64decode(audio.audios[0]), winsound.SND_MEMORY)


def run():
    root = tk.Tk()
    root.title('Vanijen AI')
    app_assets = Path(__file__).resolve().parent / 'assets'
    if sys.platform == 'win32' and (app_assets / 'vanijen-icon.ico').is_file():
        root.iconbitmap(str(app_assets / 'vanijen-icon.ico'))
    background, panel, ink, muted = '#eee6e8', '#f7eef1', '#301d25', '#69535d'
    character_panel, character_ink = '#3b2030', '#fff0f4'
    root.configure(bg=background)
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', background=background, foreground=ink, font=('Segoe UI', 10))
    style.configure('TButton', background='#f7ebee', foreground=ink, padding=(13, 7), borderwidth=0)
    style.map('TButton', background=[('active', '#f1dce3')])
    style.configure('TEntry', fieldbackground='#ffffff', foreground=ink, insertcolor=ink, padding=6)
    style.configure('TCombobox', arrowcolor=ink)
    style.map('TCombobox', fieldbackground=[('readonly', '#f7ebee')], foreground=[('readonly', ink)])
    style.configure('Stage.TLabel', background=character_panel, foreground=character_ink)
    style.configure('Accent.TButton', background='#a4214c', foreground='#ffffff')
    style.map('Accent.TButton', background=[('active', '#83193c')])
    full_width, full_height = 900, min(670, max(545, root.winfo_screenheight()-80))
    root.geometry(f'{full_width}x{full_height}')
    root.minsize(740, 545)
    root.overrideredirect(True)
    role = tk.StringVar(value='Vaani')
    status = tk.StringVar(value='Start the mic, speak, then pause to send.')
    stage = ttk.Frame(root, padding=(20, 14, 20, 18))
    stage.pack(fill='both', expand=True)
    chrome = tk.Frame(stage, bg='#2e1b27', highlightthickness=1, highlightbackground='#613c50')
    chrome.pack(fill='x', pady=(0, 12))
    chrome_title = tk.Label(chrome, text='◆  VANIJEN  /  DESKTOP',
                            bg='#2e1b27', fg='#ffd5e3', padx=10, pady=5,
                            font=('Segoe UI', 9, 'bold'))
    chrome_title.pack(side='left')
    drag_offset = (0, 0)
    restoring_chrome = False

    def start_drag(event):
        nonlocal drag_offset
        drag_offset = (event.x_root - root.winfo_x(), event.y_root - root.winfo_y())

    def drag_window(event):
        x = max(0, min(root.winfo_screenwidth() - 84, event.x_root - drag_offset[0]))
        y = max(0, min(root.winfo_screenheight() - 48, event.y_root - drag_offset[1]))
        root.geometry(f'+{x}+{y}')

    def minimize_window():
        nonlocal restoring_chrome
        root.overrideredirect(False)
        root.iconify()
        restoring_chrome = True

    def restore_chrome(event):
        nonlocal restoring_chrome
        if event.widget is root and restoring_chrome and root.state() == 'normal':
            restoring_chrome = False
            root.overrideredirect(True)

    for region in (chrome, chrome_title):
        region.bind('<ButtonPress-1>', start_drag)
        region.bind('<B1-Motion>', drag_window)
    root.bind('<Map>', restore_chrome, add='+')
    for text, command, active in (('×', lambda: shutdown(), '#92354d'),
                                  ('−', minimize_window, '#613c50')):
        tk.Button(chrome, text=text, command=command, bg='#2e1b27', fg=character_ink,
                  activebackground=active, activeforeground=character_ink, relief='flat', bd=0,
                  width=4, font=('Segoe UI', 12)).pack(side='right', fill='y')

    header = ttk.Frame(stage)
    header.pack(fill='x', pady=(0, 10))
    brand = ttk.Frame(header)
    brand.pack(side='left')
    ttk.Label(brand, text='Vanijen AI', font=('Segoe UI', 16, 'bold')).pack(anchor='w')
    ttk.Label(brand, text='VOICE COMPANION', foreground=muted, font=('Segoe UI', 8, 'bold')).pack(anchor='w')
    ttk.Button(header, text='Settings', command=lambda: open_settings()).pack(side='right')
    picker = ttk.Combobox(header, textvariable=role, values=list(VOICES), state='readonly', width=9)
    ttk.Button(header, text='Plans', command=lambda: open_plans()).pack(side='right', padx=(6, 8))
    ttk.Button(header, text='Eyes widget', command=lambda: save_widget(True)).pack(side='right')
    picker.pack(side='right', padx=8)
    footer = ttk.Frame(stage)
    footer.pack(side='bottom', fill='x', pady=(6, 0))
    resize_handle = tk.Label(footer, text='◢', bg=background, fg=muted)
    resize_handle.pack(side='right')

    def resize_window(event):
        width = max(740, event.x_root - root.winfo_x() + 20)
        height = max(545, event.y_root - root.winfo_y() + 18)
        root.geometry(f'{width}x{height}')

    resize_handle.bind('<B1-Motion>', resize_window)
    body = ttk.Frame(stage)
    body.pack(fill='both', expand=True, pady=(8, 0))
    body.columnconfigure(1, weight=1)
    body.rowconfigure(0, weight=1)
    hero = tk.Frame(body, bg=character_panel, highlightthickness=1, highlightbackground='#613c50')
    hero.grid(row=0, column=0, sticky='nsew', padx=(0, 14))
    tk.Label(hero, text='YOUR COMPANION', bg=character_panel, fg='#edbacd',
             font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=17, pady=(16, 0))
    portrait_well = tk.Frame(hero, bg='#291824', width=306, height=302,
                             highlightthickness=1, highlightbackground='#694459')
    portrait_well.pack(padx=16, pady=(12, 0), expand=True)
    avatar = Avatar(portrait_well, portrait_height=275)
    avatar.configure(style='Stage.TLabel', background='#291824')
    avatar.place(relx=.5, rely=.5, anchor='center')
    avatar.show(role.get())
    ttk.Label(hero, textvariable=role, style='Stage.TLabel', font=('Segoe UI', 25, 'bold')).pack(
        anchor='w', padx=17, pady=(6, 17))

    frame = ttk.Frame(body)
    frame.grid(row=0, column=1, sticky='nsew')
    voice_panel = tk.Frame(frame, bg=panel, highlightthickness=1, highlightbackground='#e8d4dc')
    voice_panel.pack(side='bottom', fill='x', pady=(12, 0))
    voice_header = tk.Frame(voice_panel, bg=panel)
    voice_header.pack(fill='x', padx=12, pady=(8, 0))
    tk.Label(voice_header, text='VOICE CONTROLS', bg=panel, fg=muted,
             font=('Segoe UI', 9, 'bold')).pack(side='left')
    waveform = tk.Canvas(voice_header, width=150, height=26, bg=panel, bd=0, highlightthickness=0)
    waveform.pack(side='right')
    wave_bars = [waveform.create_line(7+i*8, 11, 7+i*8, 15, fill='#a57789', width=3,
                                      capstyle='round') for i in range(18)]
    audio_controls = tk.Frame(voice_panel, bg=panel)
    audio_controls.pack(anchor='w', padx=12, pady=(3, 0))
    phase = tk.StringVar(value='READY')
    tk.Label(voice_panel, textvariable=phase, bg='#f6e3eb', fg='#a4214c', padx=10, pady=3,
             font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=12, pady=(7, 0))
    tk.Label(voice_panel, textvariable=status, bg=panel, fg=muted, wraplength=315,
             justify='left').pack(anchor='w', padx=12, pady=(4, 8))

    transcript_header = ttk.Frame(frame)
    transcript_header.pack(fill='x', pady=(0, 4))
    ttk.Label(transcript_header, text='Transcript', font=('Segoe UI', 13, 'bold')).pack(side='left')
    copy_button = ttk.Button(transcript_header, text='Copy transcript', command=lambda: copy_transcript(), state='disabled')
    copy_button.pack(side='right')
    transcript = tk.Frame(frame, bg=background, highlightthickness=1, highlightbackground='#e8d4dc')
    transcript.pack(fill='both', expand=True)
    chat = tk.Text(transcript, height=3, wrap='word', state='disabled', bg='#fbf6f7',
                   fg=ink, relief='flat', font=('Segoe UI', 10), padx=12, pady=8)
    scrollbar = ttk.Scrollbar(transcript, orient='vertical', command=chat.yview)
    scrollbar.pack(side='right', fill='y')
    chat.configure(yscrollcommand=scrollbar.set)
    chat.pack(side='left', fill='both', expand=True)
    chat.tag_configure('speaker', foreground='#a4214c')
    stop_audio = threading.Event()

    def add_chat(speaker, text):
        chat.configure(state='normal')
        chat.insert('end', speaker + '\n', 'speaker')
        chat.insert('end', text + '\n\n')
        chat.configure(state='disabled')
        chat.see('end')
        copy_button.configure(state='normal', text='Copy transcript')

    def copy_transcript():
        text = chat.get('1.0', 'end-1c').rstrip()
        if text:
            root.clipboard_clear()
            root.clipboard_append(text)
            copy_button.configure(text='Copied')

    recording = None
    cloud_camera = tk.BooleanVar(value=False)
    detector = None
    checked_frames = 0
    frames = []
    histories = {name: [] for name in VOICES}
    capture = threading.Event()
    other_audio = threading.Event()
    turn_busy = False

    def play_other(agent, text):
        other_audio.set()
        try:
            speak(agent, text)
        finally:
            other_audio.clear()

    def confirm_camera(selected=None):
        selected = selected or role.get()
        enabled = cloud_camera.get()
        status.set('Camera: one snapshot for analysis.' if enabled else 'Camera: local preview only. Enable camera analysis to auto-send one frame.')
        open_camera(root, selected, sarvam_key, play_other, auto_analyze=enabled, report=add_chat)

    def camera_choice():
        if cloud_camera.get() and not messagebox.askyesno('Camera analysis',
                'For this session, send one snapshot to Sarvam whenever you explicitly open Camera or request it by voice? Only enable when everyone in view agrees.', parent=root):
            cloud_camera.set(False)


    def reset_turn():
        nonlocal detector, checked_frames
        frames.clear()
        detector, checked_frames = EndOfTurn(pause_seconds=0.95), 0

    def mic():
        nonlocal recording
        if recording is not None:
            capture.clear()
            recording.stop()
            recording.close()
            recording = None
            reset_turn()
            stop_audio.set()
            mic_button.configure(text='Start mic')
            status.set('Mic off')
            if not collapsed:
                avatar.show(role.get())
            return
        if not sarvam_key():
            status.set('Add your Sarvam key before starting voice chat.')
            return
        try:
            import sounddevice as sd
            def receive(data, *_):
                if capture.is_set() and not other_audio.is_set():
                    frames.append(bytes(data))
            reset_turn()
            recording = sd.RawInputStream(samplerate=16000, channels=1, dtype='int16', callback=receive)
            recording.start()
            if not turn_busy:
                capture.set()
        except Exception as exc:
            if recording is not None:
                recording.close()
            recording = None
            status.set(f'Microphone unavailable ({type(exc).__name__}).')
            return
        mic_button.configure(text='Mic off')
        status.set('Mic on · listening for your next turn')
        if not collapsed:
            avatar.show(role.get(), 'listening')

    def send_turn():
        nonlocal turn_busy
        capture.clear()
        audio = b''.join(frames)
        reset_turn()
        if not audio:
            capture.set()
            return
        turn_busy = True
        selected = role.get()
        status.set('Sending voice…')
        if not collapsed:
            avatar.show(selected, 'thinking')
        stop_audio.clear()

        def done():
            nonlocal turn_busy
            turn_busy = False
            end_speech()
            if recording is not None:
                reset_turn()
                capture.set()
                if not status.get().startswith('Voice chat failed'):
                    status.set('Mic on · listening for your next turn')
                if not collapsed:
                    avatar.show(role.get(), 'listening')
            else:
                if not collapsed:
                    avatar.show(role.get())

        def worker():
            try:
                from voice_chat import converse
                converse(selected, VOICES[selected], audio, histories[selected],
                         lambda msg: root.after(0, status.set, msg),
                         lambda agent: root.after(0, confirm_camera, agent),
                         lambda target: root.after(0, switch_agent, target),
                         lambda speaker, mood: root.after(0, show_speech_popup, speaker, mood),
                         lambda speaker, text: root.after(0, add_chat, speaker, text), stop_audio)
            except Exception as exc:
                root.after(0, status.set, f'Voice chat failed ({type(exc).__name__}). Check key, internet and credits.')
            finally:
                root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def show_news(query=''):
        panel = tk.Toplevel(root)
        panel.title('Research headlines' if query else 'Jansen | News briefing')
        panel.geometry('700x360')
        body = ttk.Frame(panel, padding=14)
        body.pack(fill='both', expand=True)
        label = ttk.Label(body, text='Fetching public headlines…', wraplength=650)
        label.pack(anchor='w')

        def render(items):
            if not panel.winfo_exists():
                return
            label.configure(text='Headline research • Google News India' if items else 'No headlines available right now.')
            for title, link, source, published in items:
                text = f'{title} | {source} {published}'
                line = ttk.Label(body, text=text, wraplength=650, cursor='hand2', foreground='#1759aa')
                line.pack(anchor='w', pady=5)
                line.bind('<Button-1>', lambda _event, url=link: webbrowser.open(url))
            if items and not query:
                def read():
                    def audio():
                        try:
                            play_other('Jansen', 'सर, मुझे Aksh sir ने बनाया है। आज की headlines। ' + '। '.join(row[0] for row in items[:3]))
                        except Exception:
                            root.after(0, status.set, 'News voice failed. Check Sarvam key and credits.')
                    threading.Thread(target=audio, daemon=True).start()
                ttk.Button(body, text='Jansen: Read top 3', command=read).pack(anchor='w', pady=8)

        def worker():
            try:
                items = headlines(query)
            except Exception:
                items = []
            root.after(0, render, items)
        threading.Thread(target=worker, daemon=True).start()

    def select_role(_event=None):
        if not collapsed:
            avatar.show(role.get())
        if role.get() == 'Jansen':
            show_news()

    def switch_agent(target):
        if role.get() != target:
            role.set(target)
            select_role()

    def research_topic():
        query = simpledialog.askstring('Research', 'Topic to look up:', parent=root)
        if query and query.strip():
            show_news(query.strip())

    picker.bind('<<ComboboxSelected>>', select_role)
    def branded_key_dialog():
        popup = tk.Toplevel(root, bg='#17151d')
        popup.title('Vanijen AI · Voice setup')
        popup.transient(root)
        popup.resizable(False, False)
        panel = ttk.Frame(popup, padding=22)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='Connect Sarvam', font=('Segoe UI', 19, 'bold')).pack(anchor='w')
        ttk.Label(panel, text='One key for both agents. Saved only on this device.').pack(anchor='w', pady=(4, 10))
        field = ttk.Entry(panel, width=43, show='•')
        field.pack(fill='x')
        result = []
        def save(_event=None):
            result.append(field.get())
            popup.destroy()
        row = ttk.Frame(panel)
        row.pack(fill='x', pady=(12, 0))
        ttk.Button(row, text='Save key', command=save, style='Accent.TButton').pack(side='right')
        ttk.Button(row, text='Skip', command=popup.destroy).pack(side='right', padx=6)
        popup.bind('<Return>', save)
        popup.grab_set()
        field.focus_set()
        root.wait_window(popup)
        return result[0] if result else None

    def setup_key(quiet=False):
        config = APP_HOME / '.env'
        try:
            lines = config.read_text(encoding='utf-8-sig').splitlines() if config.is_file() else []
            if quiet and (os.getenv('SARVAM_API_KEY', '').strip() or any(
                name.strip() == 'SARVAM_API_KEY' and value.strip()
                for name, _, value in (line.partition('=') for line in lines)
            )):
                return
            key = branded_key_dialog()
            if key is None:
                return
            key = key.strip()
            if not key or any(char.isspace() for char in key):
                messagebox.showwarning('Sarvam setup', 'Paste a non-empty key without spaces.', parent=root)
                return
            lines = [line for line in lines if line.partition('=')[0].strip() != 'SARVAM_API_KEY']
            config.write_text('\n'.join([*lines, 'SARVAM_API_KEY=' + key]) + '\n', encoding='utf-8')
            os.environ['SARVAM_API_KEY'] = key
            status.set('Sarvam key saved locally. Try Start mic.')
        except OSError:
            messagebox.showerror('Sarvam setup', 'Could not save the key. Move the app to a writable folder.', parent=root)


    mic_button = ttk.Button(audio_controls, text='Start mic', command=mic, style='Accent.TButton')
    mic_button.pack(side='left', padx=(0,6))
    ttk.Button(audio_controls, text='Stop reply', command=stop_audio.set).pack(side='left')
    ttk.Button(audio_controls, text='Inspect Camera', command=confirm_camera).pack(side='left', padx=(6, 0))
    # The desktop shortcut starts this small companion window; expand reuses the same session.
    widget = ttk.Frame(root, padding=3)
    collapsed = False
    eyes = {name: tk.PhotoImage(file=str(app_assets / (name.lower() + '-eyes.png')))
            for name in VOICES if (app_assets / (name.lower() + '-eyes.png')).is_file()}
    strip = tk.Frame(widget, bg='#17151c', padx=5, pady=2, highlightthickness=1, highlightbackground='#f8f5fa')
    style.configure('Dock.TFrame', background='#17151c')
    widget.configure(style='Dock.TFrame')
    def mini_button(text, command, image=None):
        button = tk.Button(strip, text=text, image=image, command=command,
                           bg='#241e29', fg='#f4e7ef', activebackground='#493747',
                           activeforeground='#ffffff', bd=0, highlightthickness=0, cursor='hand2')
        button.pack(side='left', padx=2)
        return button

    mini_button('⇄', lambda: swap_widget_agent())
    eye_button = mini_button('Open Vanijen', lambda: toggle_widget(False), eyes.get(role.get()))
    mic_meter = tk.Canvas(strip, width=36, height=28, bg='#17151c', bd=0,
                          highlightthickness=1, highlightbackground='#928c99', cursor='hand2')
    mic_meter.pack(side='left', padx=3)
    meter_bars = [mic_meter.create_line(7 + i*6, 12, 7 + i*6, 17,
                                       fill='#f7f3fa', width=2, capstyle='round') for i in range(5)]
    mic_meter.bind('<Button-1>', lambda _event: mic())
    mic_meter.configure(takefocus=True)
    mic_meter.bind('<space>', lambda _event: mic())
    mic_meter.bind('<Return>', lambda _event: mic())
    mini_button('↗', lambda: toggle_widget(False))

    meter_level = 0.0

    def update_meter():
        nonlocal checked_frames, meter_level
        level = 0.0
        listening = recording is not None and capture.is_set() and not other_audio.is_set()
        block = frames[-1] if listening and frames else b''
        if block:
            samples = array('h', block)
            rms = sqrt(sum(n*n for n in samples) / len(samples))
            level = min(1.0, max(0.0, (rms - 250) / 2600))
        meter_level = max(level, meter_level * .6) if listening else 0.0
        level = meter_level
        for i, bar in enumerate(meter_bars):
            weight = (1.0 - .23 * abs(i-2))
            half = 2 + (1 + 9*level) * weight
            x = 7 + i*6
            mic_meter.coords(bar, x, 14-half, x, 14+half)
            mic_meter.itemconfigure(bar, fill='#d0b7ff' if listening else '#817795')
        if recording is not None and capture.is_set() and detector is not None:
            count = len(frames)
            ended = any(detector.feed(block) for block in frames[checked_frames:count])
            checked_frames = count
            if ended or (detector.voiced >= 2400 and len(frames) > 1 and sum(map(len, frames)) >= 24*32000):
                send_turn()
            elif detector.voiced < 2400 and detector.quiet >= 32000:
                reset_turn()
        phase.set('SPEAKING' if speaking else 'THINKING' if turn_busy else
                  'LISTENING' if recording is not None and capture.is_set() else 'READY')
        for i, bar in enumerate(wave_bars):
            x = 7 + i*8
            half = 2 + 10*level*(.35 + .65*(1-abs(i-8.5)/9))
            waveform.coords(bar, x, 13-half, x, 13+half)
            waveform.itemconfigure(bar, fill='#a4214c' if listening else '#a57789')
        root.after(45, update_meter)

    root.after(0, update_meter)

    def swap_widget_agent():
        close_speech_popup()
        role.set('Jansen' if role.get() == 'Vaani' else 'Vaani')
        if hovering or speaking:
            reveal_cutout(role.get())

    role.trace_add('write', lambda *_: eye_button.configure(image=eyes.get(role.get()) or ''))

    def toggle_widget(compact):
        nonlocal collapsed, hovering
        collapsed = compact
        if compact:
            avatar.stop()
            root.minsize(1, 1)
            stage.pack_forget()
            widget.pack(fill='both', expand=True)
            root.overrideredirect(True)
            root.attributes('-topmost', True)
            x = max(0, (root.winfo_screenwidth() - 249) // 2)
            y = 8
            root.geometry(f'249x53+{x}+{y}')
            if speaking:
                reveal_cutout(role.get())
        else:
            hovering = False
            close_speech_popup()
            widget.pack_forget()
            root.overrideredirect(True)
            root.attributes('-topmost', False)
            root.minsize(740, 545)
            root.geometry(f'{full_width}x{full_height}')
            root.update_idletasks()
            root.geometry('+%d+%d' % (max(0, (root.winfo_screenwidth()-full_width)//2), max(0, (root.winfo_screenheight()-full_height)//2)))
            stage.pack(fill='both', expand=True)
            avatar.show(role.get())

    speech_popup = None
    hovering = speaking = False
    strip_shift = strip_target = 0
    strip.place(relx=.5, y=2, anchor='n')

    def slide_strip(target):
        nonlocal strip_target
        strip_target = target

    def update_strip():
        nonlocal strip_shift
        if strip_shift != strip_target:
            strip_shift += 1 if strip_shift < strip_target else -1
            strip.place_configure(y=2 + strip_shift)
        root.after(22, update_strip)

    root.after(0, update_strip)
    cutouts = {name: tk.PhotoImage(file=str(app_assets / (name.lower() + '-clean-cutout.png')))
               for name in VOICES if (app_assets / (name.lower() + '-clean-cutout.png')).is_file()}

    def reveal_cutout(speaker):
        nonlocal speech_popup
        if not collapsed or speaker not in cutouts or speech_popup is not None:
            return
        slide_strip(6)
        picture = cutouts[speaker]
        speech_popup = popup = tk.Toplevel(root)
        popup.overrideredirect(True)
        popup.attributes('-topmost', True)
        chroma = '#010203'
        popup.configure(bg=chroma)
        if sys.platform == 'win32':
            popup.wm_attributes('-transparentcolor', chroma)
        tk.Label(popup, image=picture, bg=chroma, bd=0).pack()
        width, height = picture.width(), picture.height()
        left, top = root.winfo_rootx(), root.winfo_rooty()
        screen = root.winfo_screenwidth()
        start_x, direction = left - width - 12, -1
        if start_x < 0:
            start_x, direction = left + root.winfo_width() + 12, 1
        if start_x + width > screen:
            start_x, top, direction = max(0, left), top + root.winfo_height() + 12, 0

        def glide(step=0):
            if speech_popup is not popup:
                return
            eased = 1 - (1 - step / 22) ** 4
            x = max(0, min(screen - width, round(start_x + direction * 14 * eased)))
            popup.geometry(f'{width}x{height}+{x}+{round(top + 8 * eased)}')
            if step < 22:
                root.after(16, glide, step + 1)

        glide()
        root.lift()

    def show_speech_popup(speaker, mood):
        nonlocal speaking
        if role.get() != speaker:
            return
        status.set(speaker + ' is speaking…')
        speaking = True
        if collapsed:
            reveal_cutout(speaker)
        else:
            avatar.show(speaker, mood)

    def close_speech_popup():
        nonlocal speech_popup
        if speech_popup is not None and speech_popup.winfo_exists():
            speech_popup.destroy()
        speech_popup = None
        slide_strip(0)

    def end_speech():
        nonlocal speaking
        speaking = False
        if status.get().endswith('is speaking…'):
            status.set('Ready' if not stop_audio.is_set() else 'Playback stopped.')
        if not hovering:
            close_speech_popup()

    def hover_enter(_event):
        nonlocal hovering
        hovering = True
        reveal_cutout(role.get())

    def hover_leave(_event):
        nonlocal hovering
        def settle():
            nonlocal hovering
            x, y = root.winfo_pointerxy()
            left, top = eye_button.winfo_rootx(), root.winfo_rooty()
            hovering = (collapsed and left <= x < left + eye_button.winfo_width()
                        and top <= y < top + root.winfo_height())
            if not hovering and not speaking:
                close_speech_popup()
        root.after(45, settle)

    widget.bind('<Leave>', hover_leave, add='+')
    eye_button.bind('<Enter>', hover_enter, add='+')
    eye_button.bind('<Leave>', hover_leave, add='+')

    preference = APP_HOME / 'widget.preference'

    def save_widget(allowed):
        try:
            preference.write_text('on' if allowed else 'off', encoding='utf-8')
        except OSError:
            status.set('Could not save widget preference; it applies for this session.')
        if allowed:
            toggle_widget(True)

    def first_launch():
        setup_key(quiet=True)
        if not sarvam_key():
            status.set('Add a Sarvam key to enable voice chat.')
            return
        if preference.is_file() and preference.read_text(encoding='utf-8').strip() == 'on':
            toggle_widget(True)

    plans = None

    def open_plans():
        nonlocal plans
        if plans is not None and plans.winfo_exists():
            plans.lift()
            return
        plans = tk.Toplevel(root)
        plans.title('Vanijen AI — Plans')
        plans.transient(root)
        content = ttk.Frame(plans, padding=18)
        content.pack(fill='both', expand=True)
        ttk.Label(content, text='Vanijen plans', font=('Segoe UI', 18, 'bold')).pack(anchor='w')
        ttk.Label(content, text='Same desktop UI and eyes widget on every plan.', foreground=muted).pack(anchor='w')
        for title, detail in (
            ('Free · ₹0', 'Available now in guest mode. Use your own Sarvam key for voice.'),
            ('Pro · Coming soon', 'Plans, pricing and features will be announced closer to launch.'),
        ):
            card = tk.Frame(content, bg=panel, padx=12, pady=8)
            card.pack(fill='x', pady=(8, 0))
            tk.Label(card, text=title, bg=panel, fg=ink, font=('Segoe UI', 11, 'bold')).pack(anchor='w')
            tk.Label(card, text=detail, bg=panel, fg=muted, wraplength=390, justify='left').pack(anchor='w')

    account_client = AccountClient(APP_HOME)
    account_window = None
    account_snapshot = None
    account_busy = False

    def open_account():
        nonlocal account_window
        if account_window is not None and account_window.winfo_exists():
            account_window.lift()
            return
        account_window = window = tk.Toplevel(root)
        window.title('Vanijen AI — Account & Plan')
        window.transient(root)
        content = ttk.Frame(window, padding=18)
        content.pack(fill='both', expand=True)
        ttk.Label(content, text='Account & Plan', font=('Segoe UI', 18, 'bold')).pack(anchor='w')
        detail = tk.StringVar()
        ttk.Label(content, textvariable=detail, wraplength=360, justify='left').pack(anchor='w', pady=8)
        actions = ttk.Frame(content)
        actions.pack(anchor='w')

        def render(message=None):
            signed_in = bool(account_client.token and account_snapshot is not None)
            if signed_in:
                plan = {'free': 'Free', 'annual': 'Pro Annual', 'lifetime': 'Pro Lifetime'}.get(account_snapshot.get('plan'), 'Unknown')
                headline = 'Signed in · ' + plan
            else:
                headline = 'Guest · Free'
            lines = [headline, 'Voice: use your own Sarvam key. Hosted voice is not live yet.']
            if not account_client.configured:
                lines.append('Google sign-in is not configured in this build.')
            if message:
                lines.append(message)
            detail.set('\n'.join(lines))
            sign_in.configure(state='normal' if account_client.configured and not account_busy and not signed_in else 'disabled')
            refresh.configure(state='normal' if signed_in and not account_busy else 'disabled')
            sign_out.configure(state='normal' if account_client.token and not account_busy else 'disabled')

        def run_account(action):
            nonlocal account_busy, account_snapshot
            if account_busy:
                return
            account_busy = True
            result = Queue()
            render('Complete sign-in in your browser…' if action == 'sign_in' else 'Updating account…')

            def worker():
                try:
                    result.put((True, getattr(account_client, action)()))
                except Exception:
                    result.put((False, None))

            def done():
                nonlocal account_busy, account_snapshot
                try:
                    success, snapshot = result.get_nowait()
                except Empty:
                    root.after(100, done)
                    return
                account_busy = False
                account_snapshot = snapshot if success else None
                if window.winfo_exists():
                    render(None if success else 'Account could not be verified. Try signing in again.')
                elif account_window is not None and account_window.winfo_exists():
                    account_window.destroy()
                    open_account()

            threading.Thread(target=worker, daemon=True).start()
            root.after(100, done)

        sign_in = ttk.Button(actions, text='Sign in with Google', command=lambda: run_account('sign_in'))
        refresh = ttk.Button(actions, text='Refresh plan', command=lambda: run_account('status'))
        sign_out = ttk.Button(actions, text='Sign out', command=lambda: run_account('sign_out'))
        for button in (sign_in, refresh, sign_out):
            button.pack(side='left', padx=(0, 6))
        render()

    settings = None

    def open_private_clips():
        try:
            VAANI_CLIPS.mkdir(parents=True, exist_ok=True)
            if sys.platform == 'win32':
                os.startfile(VAANI_CLIPS)
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', str(VAANI_CLIPS)])
            else:
                subprocess.Popen(['xdg-open', str(VAANI_CLIPS)])
        except OSError:
            messagebox.showerror('Vaani motion clips', 'Could not open the local clips folder.', parent=root)
            return
        messagebox.showinfo('Vaani motion clips',
                            'Add idle.mp4, listening.mp4, thinking.mp4 or mock_gussa.mp4. '
                            'Restart Vanijen after copying clips. Clips stay on this device.', parent=root)

    def open_settings():
        nonlocal settings
        if settings is not None and settings.winfo_exists():
            settings.lift()
            return
        settings = tk.Toplevel(root)
        settings.title('Vanijen AI — Settings')
        settings.configure(bg=background)
        settings.transient(root)
        content = ttk.Frame(settings, padding=18)
        content.pack(fill='both', expand=True)
        ttk.Label(content, text='Settings', font=('Segoe UI', 18, 'bold')).pack(anchor='w')
        for label, action in (
            ('Account & Plan', open_account), ('Sarvam API key', setup_key), ('Camera preview', confirm_camera),
            ('Open local Vaani clips folder', open_private_clips),
            ('Research', research_topic), ('News briefing', show_news),
            ('Open eyes widget', lambda: (settings.destroy(), save_widget(True))),
            ('Keep full app on launch', lambda: save_widget(False)),
        ):
            ttk.Button(content, text=label, command=action).pack(fill='x', pady=(5, 0))
        ttk.Checkbutton(content, text='Allow camera analysis', variable=cloud_camera,
                        command=camera_choice).pack(anchor='w', pady=(10, 0))

    root.after(200, first_launch)

    def shutdown():
        if recording is not None:
            mic()
        stop_audio.set()
        root.destroy()
    root.protocol('WM_DELETE_WINDOW', shutdown)
    root.bind('<Alt-F4>', lambda _event: shutdown())
    root.mainloop()


if __name__ == '__main__':
    run()
