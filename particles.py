import math
import random

class Particle:
    def __init__(self, x, y, color, w, h):
        self.home_x = x - w // 2
        self.home_y = y - h // 2
        self.home_z = 0 
        
        # text target will be set later
        self.text_x = self.home_x 
        self.text_y = self.home_y
        
        self.x = self.home_x
        self.y = self.home_y
        self.z = self.home_z
        
        self.orig_color = color  
        self.color = color       
        
        # vortex randomness
        self.vortex_z = random.randint(0, 2000) 
        self.angle_offset = random.uniform(0, math.pi * 2)
        
        self.cx = w // 2
        self.cy = h // 2
        
        # organic transition offset
        self.activation_offset = random.uniform(0.0, 0.4)

    def set_text_target(self, tx, ty):
        self.text_x = tx
        self.text_y = ty

    def update(self, chaos, text_val, pan, gravity_active, hand_pos):
        # hand_pos is the raw (x,y) of the hand on screen
        if gravity_active and hand_pos:
            self.color = (0, 255, 0) # bright green
            
            # center coordinates of the particle relative to screen
            px = self.x + self.cx
            py = self.y + self.cy
            
            # vector to hand
            dx = hand_pos[0] - px
            dy = hand_pos[1] - py
            dist = math.sqrt(dx*dx + dy*dy) + 1 # avoid div/0
            
            # suction force (inverse square law-ish)
            force = 5000 / dist
            
            # cap max speed so it doesnt explode
            if force > 50: force = 50
            
            # move towards hand
            vx = (dx / dist) * force
            vy = (dy / dist) * force
    
            #nolerp
            self.x += vx
            self.y += vy
            
            # pull z towards 0 so it looks like its on the screen plane
            self.z = self.z * 0.9 
            
            return 
            
        else:
            self.color = self.orig_color

        
        # animation curve
        if chaos <= self.activation_offset: t_chaos = 0.0
        elif chaos >= 1.0: t_chaos = 1.0
        else: t_chaos = (chaos - self.activation_offset) / (1.0 - self.activation_offset)
        
        # ease in-out
        t_chaos = t_chaos * t_chaos * (3 - 2 * t_chaos) 
        
        # update tunnel z
        self.vortex_z -= 10 
        if self.vortex_z < -500: self.vortex_z = 2000
        
        # spin math
        radius = math.sqrt(self.home_x**2 + self.home_y**2)
        angle = math.atan2(self.home_y, self.home_x) + self.angle_offset + (self.vortex_z * 0.005)
        
        vx = math.cos(angle) * radius * 2.5
        vy = math.sin(angle) * radius * 2.5
        
        def lerp(a, b, t): return a + (b - a) * t

        # blend home -> vortex
        tx = lerp(self.home_x, vx, t_chaos)
        ty = lerp(self.home_y, vy, t_chaos)
        tz = lerp(self.home_z, self.vortex_z, t_chaos)
        
        # blend result -> text
        fx = lerp(tx, self.text_x, text_val)
        fy = lerp(ty, self.text_y, text_val)
        fz = lerp(tz, 0, text_val)
        
        # apply pan offset
        self.x = fx + pan[0]
        self.y = fy + pan[1]
        self.z = fz

    def draw(self, screen):
        fov = 400
        scale = fov / (fov + self.z) if (fov + self.z) != 0 else 1
        
        sx = int(self.x * scale + self.cx)
        sy = int(self.y * scale + self.cy)

        if 0 <= sx < screen.get_width() and 0 <= sy < screen.get_height():
            size = int(scale * 3)
            size = max(1, min(size, 5))
            
            if size == 1:
                screen.set_at((sx, sy), self.color)
            else:
                screen.fill(self.color, (sx, sy, size, size))