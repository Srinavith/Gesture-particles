import cv2
import mediapipe as mp
import math

class HandTracker:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )

    def process(self, frame):
        # mediapipe expects rgb, opencv gives bgr
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(frame_rgb)

    def get_hand_data(self, screen_w, screen_h):
        if not self.results.multi_hand_landmarks:
            return None
            
        landmarks = self.results.multi_hand_landmarks[0]
        lm = landmarks.landmark
        
        # calculate rough palm center
        wrist = lm[0]
        mid_mcp = lm[9]
        cx = int((wrist.x + mid_mcp.x) / 2 * screen_w)
        cy = int((wrist.y + mid_mcp.y) / 2 * screen_h)
        
        # get y coords (0 is top of screen)
        # tips
        index_tip = lm[8].y
        mid_tip = lm[12].y
        ring_tip = lm[16].y
        pinky_tip = lm[20].y
        
        # pips (knuckles)
        index_pip = lm[6].y
        mid_pip = lm[10].y
        ring_pip = lm[14].y
        pinky_pip = lm[18].y

        # check open/closed (tip above pip = open)
        index_up = index_tip < index_pip
        mid_up = mid_tip < mid_pip
        ring_up = ring_tip < ring_pip
        pinky_up = pinky_tip < pinky_pip
        
        open_fingers = sum([index_up, mid_up, ring_up, pinky_up])
        
        # pinch distance (thumb tip vs index tip)
        dx = lm[4].x - lm[8].x
        dy = lm[4].y - lm[8].y
        # 0.05 is a magic number but works for webcam distance
        is_pinch = math.sqrt(dx*dx + dy*dy) < 0.05
        
        gesture = "OPEN"
        
       
        # looser check: index/mid MUST be up. ring/pinky can be down OR just lower than index/mid
        is_victory = False
        if index_up and mid_up:
            # allow ring/pinky to be slightly up as long as they are lower than the peace fingers
            ring_valid = (not ring_up) or (ring_tip > index_tip + 0.1)
            pinky_valid = (not pinky_up) or (pinky_tip > mid_tip + 0.1)
            if ring_valid and pinky_valid:
                is_victory = True
        if open_fingers == 0:
            gesture = "FIST"
        elif is_victory:
            gesture = "VICTORY"
        # strict pinch: needs to be pinching AND have other fingers open
        #to prevent strict = pinch
        elif is_pinch and open_fingers >= 2: 
            gesture = "PINCH"
        
        return {'pos': (cx, cy), 'gesture': gesture}