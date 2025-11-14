import pygame

pygame.mixer.init()

# Load alert sound 
ALERT_SOUND = "music.mp3"

def play_alert():
    """Start playing alert music"""
    if not pygame.mixer.music.get_busy():
        pygame.mixer.music.load(ALERT_SOUND)
        pygame.mixer.music.play(-1)  # loop until stopped

def stop_alert():
    """Stop playing alert music"""
    if pygame.mixer.music.get_busy():
        pygame.mixer.music.stop()
