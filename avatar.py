"""Local silent playback of the selected Vaani reaction clips."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from app_paths import VAANI_CLIPS


def find_local_clip(state):
    names = {'idle': ('idle',), 'listening': ('listening',),
             'thinking': ('thinking',), 'mock_gussa': ('mock_gussa', 'thinking')}
    legacy = Path(__file__).resolve().parent / 'assets' / 'vaani'
    return next((folder / (name + '.mp4') for folder in (VAANI_CLIPS, legacy)
                 for name in names.get(state, ()) if (folder / (name + '.mp4')).is_file()), None)


class Avatar(ttk.Label):
    def __init__(self, parent, portrait_height=320):
        super().__init__(parent, text='Vaani')
        self.portrait_height = portrait_height
        self.cap = self.timer = self.image = None
        self.state = None
        self.bind('<Destroy>', lambda _: self.stop())

    def stop(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.state = None

    def show_vaani_portrait(self):
        file = Path(__file__).resolve().parent / 'assets' / 'vaani-portrait.png'
        self.image = tk.PhotoImage(file=str(file)) if file.is_file() else None
        self.configure(image=self.image or '', text='' if self.image else 'Vaani')

    def show(self, role, state='idle'):
        if role != 'Vaani':
            self.stop()
            asset = Path(__file__).resolve().parent / 'assets' / ('jansen-thinking.png' if state == 'thinking' else 'jansen-anime.png')
            self.image = tk.PhotoImage(file=str(asset)) if asset.is_file() else None
            if self.image and self.image.height() > self.portrait_height:
                self.image = self.image.subsample(2, 2)
            self.configure(image=self.image or '', text='' if self.image else 'Jansen')
            return
        if state == self.state:
            return
        self.stop()
        self.state = state
        asset = find_local_clip(state)
        if asset is None:
            self.show_vaani_portrait()
            return
        try:
            import cv2
        except ImportError:
            self.show_vaani_portrait()
            return
        cap = cv2.VideoCapture(str(asset))
        if not cap.isOpened():
            cap.release()
            self.show_vaani_portrait()
            return
        self.cap = cap
        delay = max(15, round(1000 / (cap.get(cv2.CAP_PROP_FPS) or 25)))

        displayed = False

        def frame():
            nonlocal displayed
            self.timer = None
            ok, image = cap.read()
            if not ok:
                if state == 'idle':
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, image = cap.read()
                if not ok:
                    cap.release()
                    self.cap = None
                    if not displayed:
                        self.show_vaani_portrait()
                    return  # Hold the last valid frame until the next app state.
            source_height, source_width = image.shape[:2]
            scale = self.portrait_height / max(source_height, source_width)
            width, height = max(1, round(source_width * scale)), max(1, round(source_height * scale))
            image = cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            self.image = tk.PhotoImage(data=f'P6\n{width} {height}\n255\n'.encode() + rgb.tobytes(), format='PPM')
            self.configure(image=self.image, text='')
            displayed = True
            self.timer = self.after(delay, frame)
        frame()
