import cv2
from vision.yawn_detection import YawnDetector
 
 
def initialize_camera(index=0, width=640, height=480):
    cap = cv2.VideoCapture(index)
 
    if not cap.isOpened():
        raise Exception("No se pudo abrir la cámara")
 
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
 
    return cap
 
 
def main():
    cap = initialize_camera(index=1)
    detector = YawnDetector()
 
    print("Presioná 'q' para salir")
 
    while True:
        ret, frame = cap.read()
 
        if not ret:
            print("Error leyendo frame")
            break
 
        frame, yawn = detector.detect(frame)
 
        if yawn:
            print("Bostezo detectado")
 
        cv2.imshow("Driver Monitoring", frame)
 
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
 
    cap.release()
    cv2.destroyAllWindows()
    print("Cámara liberada correctamente")
 
 
if __name__ == "__main__":
    main()