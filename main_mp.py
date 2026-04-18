import cv2
from services.input.camera_service import CameraService
from vision.mediapipe_detector import Mediapipe_Detector
from vision.fatigue_analyzer import FatigueAnalyzer
import time

def main():
    camera = CameraService(index=0, width=640, height=480)
    camera.start()

    detector = Mediapipe_Detector()
    
    analyzer = FatigueAnalyzer()

    print("Presioná 'q' para salir")

    try:
        while True:
            frame = camera.get_latest_frame()

            if frame is None:
                time.sleep(0.01)
                continue

            frame, yawn, eyes_closed, closed_frames, nod, nod_count, mouth_open = detector.detect(frame)

            # debug visual
            if yawn:
                cv2.putText(frame, "YAWN", (30, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

            if eyes_closed:
                cv2.putText(frame, "EYES CLOSED", (30, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

            cv2.putText(frame, f"Closed frames: {closed_frames}", (30, 110),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

            cv2.putText(frame, f"Nods: {nod_count}", (30, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

            cv2.imshow("Driver Monitoring (MP)", frame)
            
            events = analyzer.update(yawn, eyes_closed, closed_frames, nod, mouth_open)

            for event in events:
                print("EVENT:", event)

                if event == "DROWSY":
                    cv2.putText(frame, "DORMIDA", (30, 200),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

                if event == "FATIGUE_YAWN":
                    cv2.putText(frame, "MUCHO BOSTEZO", (30, 240),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,255), 2)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:
        camera.stop()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
