import cv2
import imagezmq

imageHub = imagezmq.ImageHub()

while True:
    name, frame = imageHub.recv_image()
    imageHub.send_reply(b'OK')

    cv2.imshow("Pi Camera Feed", frame)

    if cv2.waitKey(1) == 27:
        break

cv2.destroyAllWindows()