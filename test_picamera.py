import cv2

cam = cv2.VideoCapture(0)
if not cam.isOpened():
    print("카메라를 열 수 없습니다.")
else:
    print("카메라가 정상적으로 작동합니다!")
cam.release()
