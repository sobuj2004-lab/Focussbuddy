import cv2
import alert_system
import logger

def start_focus_detection():
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Error: Camera not found!")
        return

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error: Failed to capture frame!")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)

        if len(faces) > 0:   # Face পাওয়া গেছে → Focused
            status = "Focused"
            alert_system.stop_alert()   # Music বন্ধ
        else:                # Face পাওয়া যায়নি → Not Focused
            status = "Not Focused"
            alert_system.play_alert()   # Music চালু

        logger.log_focus(status)

        cv2.putText(frame, status, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.imshow("FocusBuddy", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
