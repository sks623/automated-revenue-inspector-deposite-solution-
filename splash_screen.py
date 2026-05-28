"""
Splash Screen Module for Revenue Collection Management System
Plays animation logo video on application startup
"""

import cv2
import tkinter as tk
from pathlib import Path
import time


class SplashScreen:
    def __init__(self, video_path, on_complete_callback):
        """
        Initialize splash screen with video player

        Args:
            video_path: Path to video file (animation logo.mp4)
            on_complete_callback: Function to call when video finishes
        """
        self.video_path = Path(video_path)
        self.on_complete_callback = on_complete_callback

        # Create fullscreen window
        self.root = tk.Tk()
        self.root.title("SKS Deposit")

        # Get screen dimensions
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()

        # Create canvas for video frames
        self.canvas = tk.Canvas(
            self.root,
            width=self.screen_width,
            height=self.screen_height,
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack()

        # Center window
        self.root.geometry(f"{self.screen_width}x{self.screen_height}+0+0")
        self.root.overrideredirect(True)  # Remove window decorations

        # Force window to update and render
        self.root.update_idletasks()

        # Load video
        self.video = cv2.VideoCapture(str(self.video_path))

        if not self.video.isOpened():
            print(f"Error: Could not open video file: {self.video_path}")
            self.close()
            return

        # Get video properties
        self.fps = self.video.get(cv2.CAP_PROP_FPS)
        self.frame_delay = int(1000 / self.fps) if self.fps > 0 else 30

        # Start playing
        self.play_video()

    def play_video(self):
        """Play video frame by frame"""
        ret, frame = self.video.read()

        if ret:
            # Convert BGR to RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Get frame dimensions
            frame_height, frame_width = frame_rgb.shape[:2]

            # Calculate scaling to fit screen while maintaining aspect ratio
            # Use stored screen dimensions instead of winfo_width/height
            scale_width = self.screen_width / frame_width
            scale_height = self.screen_height / frame_height
            scale = min(scale_width, scale_height)

            # Calculate new dimensions
            new_width = int(frame_width * scale)
            new_height = int(frame_height * scale)

            # Ensure dimensions are at least 1
            new_width = max(1, new_width)
            new_height = max(1, new_height)

            # Resize frame
            import PIL.Image
            import PIL.ImageTk

            pil_image = PIL.Image.fromarray(frame_rgb)
            pil_image = pil_image.resize((new_width, new_height), PIL.Image.LANCZOS)

            # Convert to PhotoImage
            photo = PIL.ImageTk.PhotoImage(pil_image)

            # Calculate position to center
            x = (self.screen_width - new_width) // 2
            y = (self.screen_height - new_height) // 2

            # Display frame
            self.canvas.delete("all")
            self.canvas.create_image(x, y, anchor=tk.NW, image=photo)
            self.canvas.image = photo  # Keep reference

            # Schedule next frame
            self.root.after(self.frame_delay, self.play_video)
        else:
            # Video finished
            self.close()

    def close(self):
        """Close splash screen and launch main app"""
        try:
            self.video.release()
        except:
            pass

        try:
            self.root.destroy()
        except:
            pass

        # Call the main app launch callback
        if self.on_complete_callback:
            self.on_complete_callback()

    def run(self):
        """Start the splash screen event loop"""
        self.root.mainloop()


def show_splash(video_path, on_complete_callback):
    """
    Convenience function to show splash screen

    Args:
        video_path: Path to video file
        on_complete_callback: Function to call when video finishes
    """
    splash = SplashScreen(video_path, on_complete_callback)
    splash.run()


if __name__ == "__main__":
    # Test splash screen
    def test_callback():
        print("Splash screen completed!")

    show_splash("animation logo.mp4", test_callback)
