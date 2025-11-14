import focus_detector
import alert_system
import logger

def main():
    print("=== FocusBuddy Started ===")
    print("Press 'q' to quit webcam window.\n")

    # Start focus detection (this will use your webcam)
    focus_detector.start_focus_detection()

if __name__ == "__main__":
    main()
