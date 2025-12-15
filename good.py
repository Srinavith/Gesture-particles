import pygame
import sys
import cv2
import numpy as np
import os
import random

from particles import Particle
from hand_tracker import HandTracker

# config vars
WIDTH, HEIGHT = 1000, 700
BG_COLOR = (10, 10, 10)
IMAGE_PATH = os.path.join("assets", "painting.jpg")
TEXT_TO_SHOW = "AMMA" 
STEP = 5 
FPS = 60

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Gesture Controls")
clock = pygame.time.Clock()

cap = cv2.VideoCapture(0)
tracker = HandTracker()

def spawn_particles(path):
    #to check noise
    img = cv2.imread(path)
    if img is None: 
        print("Using noise fallback...")
        img = np.random.randint(0, 255, (600, 800, 3), dtype=np.uint8)
    else: 
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # fit to screen
    target_w, target_h = 800, 600
    h, w, _ = img.shape
    scale = min(target_w / w, target_h / h)
    nw, nh = int(w * scale), int(h * scale)
    img = cv2.resize(img, (nw, nh))
    
    parts = []
    # center offset
    ox = (WIDTH - nw) // 2
    oy = (HEIGHT - nh) // 2
    
    print("Spawning particles...")
    for y in range(0, nh, STEP):
        for x in range(0, nw, STEP):
            color = tuple(img[y, x])
            parts.append(Particle(ox + x, oy + y, color, WIDTH, HEIGHT))
    return parts

def bake_text(text, p_list):
    print(f"Baking text: {text}")
    
    # temp surface for text analysis
    surf = pygame.Surface((WIDTH, HEIGHT))
    surf.fill((0, 0, 0))
    
    font = pygame.font.SysFont("Arial", 200, bold=True)
    render = font.render(text, True, (255, 255, 255))
    rect = render.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    surf.blit(render, rect)
    
    targets = []
    # scan grid
    for y in range(0, HEIGHT, 4):
        for x in range(0, WIDTH, 4):
            if surf.get_at((x, y))[0] > 100:
                targets.append((x - WIDTH//2, y - HEIGHT//2))
    
    if not targets: return

    random.shuffle(p_list)
    for i, p in enumerate(p_list):
        t = targets[i % len(targets)]
        # jitter for volume
        jx = t[0] + random.randint(-2, 2)
        jy = t[1] + random.randint(-2, 2)
        p.set_text_target(jx, jy)

# setup
particles = spawn_particles(IMAGE_PATH)
bake_text(TEXT_TO_SHOW, particles)

# state
chaos_val = 0.0      
text_val = 0.0       
pan_offset = [0, 0]
gravity_active = False 

# physics targets
t_chaos = 0.0
t_text = 0.0
t_pan = [0, 0]

is_frozen = False
grab_start = None
pan_start = [0, 0]

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False

    ret, frame = cap.read()
    if ret:
        frame = cv2.flip(frame, 1) # mirror mode
        tracker.process(frame)
        data = tracker.get_hand_data(WIDTH, HEIGHT)
        
        gravity_active = False 
        hand_pos_raw = None
        
        if data:
            gesture = data['gesture']
            pos = data['pos']
            hand_pos_raw = pos # need this for gravity well
            
            
            if gesture == "VICTORY":
                gravity_active = True
                
            if gesture == "FIST":
                if not is_frozen:
                    is_frozen = True
                    grab_start = pos
                    pan_start = list(pan_offset)
                
                # drag logic
                dx = pos[0] - grab_start[0]
                dy = pos[1] - grab_start[1]
                t_pan[0] = pan_start[0] + dx
                t_pan[1] = pan_start[1] + dy
            else:
                is_frozen = False
                t_pan = [0, 0] # reset pan

                if gesture == "PINCH":
                    t_text = 1.0
                else:
                    t_text = 0.0
                    
                # chaos control via height
                # only if idle (no text, no gravity)
                if t_text < 0.5 and not gravity_active:
                    val = 1.0 - (pos[1] / HEIGHT)
                    if val < 0.1: t_chaos = 0.0
                    elif val > 0.9: t_chaos = 1.0
                    else: t_chaos = val

        else:
            # no hands = reset
            t_chaos = 0.0
            t_text = 0.0

    # smooth lerps
    chaos_val += (t_chaos - chaos_val) * 0.1
    text_val += (t_text - text_val) * 0.1
    pan_offset[0] += (t_pan[0] - pan_offset[0]) * 0.1
    pan_offset[1] += (t_pan[1] - pan_offset[1]) * 0.1
    
    screen.fill(BG_COLOR)
    
    for p in particles:
        p.update(chaos_val, text_val, pan_offset, gravity_active, hand_pos_raw)
        p.draw(screen)

    # webcam pip
    if ret:
        pw = int(WIDTH * 0.25)
        ph = int(pw * (frame.shape[0] / frame.shape[1]))
        
        small = cv2.resize(frame, (pw, ph))
        small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        small = np.rot90(small)
        
        surf = pygame.surfarray.make_surface(small)
        
        # top right
        margin = 15
        r = surf.get_rect(topright=(WIDTH - margin, margin))
        
        pygame.draw.rect(screen, (255, 255, 255), r.inflate(4, 4), 2)
        screen.blit(surf, r)
        
        # debug 
        if data:
            f = pygame.font.SysFont("Arial", 22, bold=True)
            g = data['gesture']
            col = (255, 255, 255)
            if g == "VICTORY": col = (0, 255, 0)
            elif g == "FIST": col = (255, 0, 0)
            elif g == "PINCH": col = (0, 255, 255)
            
            lbl = f.render(g, True, col)
            screen.blit(lbl, (r.x + 10, r.y + r.height - 30))

    pygame.display.flip()
    clock.tick(FPS)

cap.release()
pygame.quit()
sys.exit()