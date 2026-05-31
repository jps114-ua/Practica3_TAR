import rclpy
from rclpy.node import Node
import time
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
from geometry_msgs.msg import Twist

class MinimalPublisher(Node):

	def __init__(self):
		super().__init__('hand_cam')
		self.publisher_ = self.create_publisher(Twist,'/cmd_vel', 10)
		timer_period = 0.5
		self.timer = self.create_timer(timer_period, self.timer_callback)
		
		self.BaseOptions = mp.tasks.BaseOptions
		self.HandLandmarker = mp.tasks.vision.HandLandmarker
		self.HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
		self.HandLandmarkerResult = mp.tasks.vision.HandLandmarkerResult
		self.VisionRunningMode = mp.tasks.vision.RunningMode

		self.latest_hand_result = None

	# Create a hand landmarker instance with the live stream mode:

	def timer_callback(self):
		msg = Twist()
		
		def print_result(result: self.HandLandmarkerResult, output_image: mp.Image, timestamp_ms: int):
			self.latest_hand_result = result
			if self.latest_hand_result and self.latest_hand_result.hand_landmarks:
				hand_landmarks = self.latest_hand_result.hand_landmarks[0]
				for i in range(6, 9):
					indice = hand_landmarks[i]
					print(f"{i}: X: {indice.x:.3f} Y: {indice.y:.3f} Z: {indice.z:.3f}")
				print(f"Diff x:{diff_x:.3f}")
				print(f"Diff y:{diff_y:.3f}")
				
				print("-----------------------------------------------------------------")
		
		model_path='/workspace/ros2_ws/src/moving/models/hand_landmarker.task'
		

		options = self.HandLandmarkerOptions(
    	base_options=self.BaseOptions(model_asset_path=model_path),
    	running_mode=self.VisionRunningMode.LIVE_STREAM,
    	result_callback=print_result)

		cap = cv2.VideoCapture(0)
		with self.HandLandmarker.create_from_options(options) as landmarker:
			while cap.isOpened():
				success, frame = cap.read()
				if not success:
					print("Ignorando frame vacío.")
					break

				frame = cv2.flip(frame, 1) # Efecto espejo
				rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
				mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

				timestamp_ms = int(time.time() * 1000)
				landmarker.detect_async(mp_image, timestamp_ms)


				if self.latest_hand_result and self.latest_hand_result.hand_landmarks:
					hand_landmarks = self.latest_hand_result.hand_landmarks[0]	
					diff_x = (hand_landmarks[8].x - hand_landmarks[6].x)
					diff_y = (hand_landmarks[8].y - hand_landmarks[6].y)
					#frame = cv2.line(frame, (hand_landmarks[6].x, hand_landmarks[6].y), (hand_landmarks[8].x, hand_landmarks[8].y), (255,0,0), 3)
					if diff_y < 0 and abs(diff_x) < 0.02:
						msg.linear.x = 0.3
						msg.angular.z = 0.0
						print('Arriba')
					elif diff_y > 0 and abs(diff_x) < 0.02:
						msg.linear.x = -0.3
						msg.angular.z = 0.0
						print('Abajo')
					elif diff_x < 0:
						msg.linear.x = 0.0
						msg.angular.z = 0.3
						print('Izquierda')
					elif diff_x > 0:
						msg.linear.x = 0.0
						msg.angular.z = -0.3
						print('Derecha')
				else:
					msg.linear.x = 0.0
					msg.angular.z = 0.0
				cv2.imshow('Camera', frame)
				self.publisher_.publish(msg)
				key = cv2.waitKey(1) & 0xFF
				# Salir con la tecla ESC (27)
				if key == 27:
				    break
		cap.release()
		cv2.destroyAllWindows()


def main(args=None):
	rclpy.init(args=args)

	minimal_publisher = MinimalPublisher()

	rclpy.spin(minimal_publisher)

	minimal_publisher.destroy_node()
	rclpy.shutdown()

if __name__ == '__main__':
	main()