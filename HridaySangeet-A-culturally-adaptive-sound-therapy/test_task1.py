import cv2
from biometrics import BiometricTracker

tracker = BiometricTracker()
cap = cv2.VideoCapture(0)

print("[INFO] Testing Task 1: MediaPipe Forehead Mesh Tracking... Press 'q' to exit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    roi, bbox, mean_rgb = tracker.get_forehead_roi(frame)

    if bbox is not None:
        x, y, w, h = bbox
        # Draw precise green box over forehead
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(frame, "Forehead ROI Locked", (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    cv2.imshow("HridaySangeet - Task 1 Test", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
tracker.close()