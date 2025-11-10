from picamera2 import Picamera2
import cv2

picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (640, 480)}  # format 일부러 지정 안 함 (기본값 확인 목적)
)
picam2.configure(config)
picam2.start()

print("✅ 테스트 시작: Q 누르면 종료됩니다.")

while True:
    frame = picam2.capture_array()
    print("Frame shape:", frame.shape)  # ✅ 여기 출력이 중요!

    cv2.imshow("Camera Test", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

picam2.stop()
cv2.destroyAllWindows()
