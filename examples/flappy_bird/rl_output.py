import pygame 
import os 
import numpy as np 
import torch
import random
from collections import deque
from Model import Linear_QNet, QTrainer
import math

os.chdir(os.path.dirname(os.path.abspath(__file__))) # look for the images next to this file, wherever it is run from

SCREEN = (640,480)
MAX_MEMORY = 100_000
BATCH_SIZE = 64 # small batches, many times (see TRAIN_EVERY)
LR = 0.0005 # at the beginning. It fades while the bird learns (see train_from_memory)
WORLD_STATES = 4 # velocity, distance to the pipes, distance to the end of the top pipe, distance to the bottom pipe
ACTION_STATES = 2 # flap, do nothing
FPS = 0 # frames per second. 0 means no limit (fastest training); try 60 to watch your agent

# THE BIRD. All the speeds are in pixels per frame
GRAVITY = 0.5 # added to the velocity in every frame
MAX_VELOCITY = 8 # the bird can't go faster than this, up or down. A flap sends it up at this speed
MAX_ANGLE = 45 # degrees. The bird faces this much up or down when it goes at MAX_VELOCITY
HITBOX = 0.8 # part of the sprite that can crash. The corners of the sprite are empty

# THE PIPES. The script decides where they go, so it doesn't matter where they were drawn
FIRST_PIPES_X = SCREEN[0]//3*2 # the first pair begins at 2/3 of the screen
PIPES_SPACING = 320 # pixels between one pair and the next. Always the same
N_PIPES = 3 # pairs of pipes in the world. When one leaves the screen, it goes back to the end of the line
PIPES_SPEED = 4
GAP_RANGE = (140, 180) # the gap between the top and the bottom pipe
MIN_PIPE = 70 # pixels of a pipe that can always be seen
PIPE_SCALE = 3.2 # the same for both, so they are equally wide.
# Invariant: a pipe is at least SCREEN[1] - MIN_PIPE - GAP_RANGE[0] tall. A shorter one would float in the air

# LEARNING
EXPLORE_MOVES = 30_000 # the random moves disappear little by little during these moves
FLAP_CHANCE = 1/30 # probability that a random move is a flap. With 1/2, the bird would live against the ceiling
TRAIN_EVERY = 2 # moves between two training steps
LEARN_MOVES = 80_000 # after these moves, the bird stops learning and only plays
REWARD = 1 # for passing a pair of PIPES. Crashing gives -REWARD. With 10, the bird learned and then forgot

# DD. GAME_OBJECT
# gameObject = GameObject()
# interp. a game object in the editor with:
# - position x and y in the screen, where coordinate is the center of the object
# - image loaded in pygame
# - object_type: agent, wall, enemy, food
class GameObject():
    def __init__(self,position, angle, object_type, img_path,scale_factor, dx=0.1,dy=0.1):
        self.x, self.y = position
        self.dx = dx
        self.dy = dy
        self.placed = False #stops following cursor once it's placed
        self.object_type = object_type
        self.image_path = img_path
        self.orig_image = pygame.image.load(img_path) #never modified, used to rebuild the image after turning
        self.image = self.orig_image
        self.rect = self.image.get_rect()
        self.rect.center = position
        self.angle = angle
        self.scale_factor =scale_factor 
        self.orig_position = tuple(position)
        self.orig_angle = angle
        self.orig_scale = scale_factor
        self.turnClockwise()
        self.scale()

        
    def draw(self, display):
        self.updateRect()
        display.blit(self.image, self.rect)
        
    def turnClockwise(self):
        # Preserve the current center position of the rectangle
        self.angle = (self.angle)%360
        previous_center = tuple(self.rect.center)
        # Rotate the image
        self.image = pygame.transform.rotate(self.image, -self.angle)  # Use -self.angle for clockwise rotation
        self.rect = self.image.get_rect(center=previous_center)  # Reassign the rect with the updated center
    
    def updateRect(self):
        self.rect.center = self.x, self.y
        
    def scale(self):
        w,h = self.image.get_size()
        previous_center = tuple(self.rect.center)
        new_size = (int(w * (self.scale_factor)), int(h * (self.scale_factor)))
        self.image = pygame.transform.scale(self.image, new_size)
        self.rect = self.image.get_rect(center=previous_center)  # Reassign the rect with the updated center

    def turn(self, rotate):
        self.angle = self.angle + rotate
        self.updateImage()
    
    # rebuild the image from the original, using the current angle and scale
    def updateImage(self):
        self.image = self.orig_image
        self.turnClockwise()
        self.scale()
        self.updateRect()
    
    def reset(self):
        self.x, self.y = self.orig_position
        self.angle = self.orig_angle
        self.updateImage()

    def update(self):
        self.update_position()
        self.update_velocity()
        # Here you can add any other helper functions that modify the behavior of the game object
        
    def update_position(self):
        pass 

    def update_velocity(self):
        pass 
    
    
# DD. AGENT
# agent = Agent()
# interp. a bird that learns, where:
# - x never changes. The pipes move, and the bird only goes up and down
# - velocity: float in [-MAX_VELOCITY, MAX_VELOCITY], pixels per frame. Negative is up, because y grows downwards
# - angle: always calculated from the velocity (see update_angle)
# - hitbox: pygame.Rect, the part that can crash. It doesn't rotate, and the rect of the sprite would grow when it does
# - score: number of PIPES that it passed
class Agent(GameObject):
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "agent", img_path, scale_factor)
        width, height = self.image.get_size()
        self.hitbox = pygame.Rect(0, 0, int(width*HITBOX), int(height*HITBOX))
        self.n_games = 0
        self.n_moves = 0 # in its whole life
        self.epsilon = 0 # randomness
        self.gamma = 0.99 # discount rate. High, because a flap has consequences many frames later
        self.memory = deque(maxlen=MAX_MEMORY) # popleft()
        self.model = Linear_QNet(WORLD_STATES, 256, ACTION_STATES)
        self.trainer = QTrainer(self.model, lr=LR, gamma=self.gamma)
    
    def reset(self):
        super().reset()
        self.isDead = False
        self.score = 0
        self.velocity = 0
        self.hitbox.center = self.x, self.y

    ############ THE BODY ############

    # FD. flap()
    # Signature: None -> None
    # purp. begin to go up as fast as possible
    def flap(self):
        self.velocity = -MAX_VELOCITY

    def update(self):
        super().update()
        self.update_angle()

    def update_position(self):
        self.y += self.velocity
        self.hitbox.center = self.x, self.y

    # gravity pulls the bird down, until it falls at the maximum velocity
    def update_velocity(self):
        self.velocity = min(self.velocity + GRAVITY, MAX_VELOCITY)

    # FD. update_angle()
    # Signature: None -> None
    # purp. face up when going up, and down when falling. It gets to MAX_ANGLE at MAX_VELOCITY
    def update_angle(self):
        self.angle = MAX_ANGLE*self.velocity/MAX_VELOCITY
        self.updateImage()

    ############ THE SENSES ############

    # FD. has_crashed()
    # Signature: PIPES -> bool
    # purp. is the bird touching a pipe, the ground or the ceiling?
    def has_crashed(self, pipes):
        outside = self.hitbox.top < 0 or self.hitbox.bottom > SCREEN[1]
        return outside or pipes.is_touching(self.hitbox)

    # FD. get_state()
    # Signature: PIPES -> state
    # purp. what the bird knows, seen from where it is. Every number is between -1 and 1, more or less:
    # - its velocity
    # - how far the next PIPES are
    # - how far the end of the top pipe is (negative: above the bird)
    # - how far the beginning of the bottom pipe is (positive: below the bird)
    def get_state(self, pipes):
        state = [self.velocity/MAX_VELOCITY,
                 (pipes.x - self.x)/PIPES_SPACING,
                 (pipes.top_end() - self.y)/SCREEN[1],
                 (pipes.bottom_start() - self.y)/SCREEN[1]]
        return np.array(state, dtype=float)

    ############ THE BRAIN ############

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done)) # popleft if MAX_MEMORY is reached

    def is_learning(self):
        return self.n_moves < LEARN_MOVES

    # learn from a few memories, chosen at random. It happens during the game, because a good bird plays very long games
    # The learning rate fades: big changes at the beginning, and small ones when the bird is already good, or it forgets
    def train_from_memory(self):
        if self.is_learning() and self.n_moves % TRAIN_EVERY == 0 and len(self.memory) > BATCH_SIZE:
            mini_sample = random.sample(self.memory, BATCH_SIZE) # list of tuples
            states, actions, rewards, next_states, dones = zip(*mini_sample)
            self.trainer.set_learning_rate(LR*(1 - self.n_moves/LEARN_MOVES))
            self.trainer.train_step(states, actions, rewards, next_states, dones)

    # the action is [1,0] to flap, or [0,1] to do nothing
    def get_action(self, state):
        # random moves: tradeoff exploration / exploitation
        self.epsilon = max(0, 1 - self.n_moves/EXPLORE_MOVES)
        if random.random() < self.epsilon:
            return [1,0] if random.random() < FLAP_CHANCE else [0,1]
        state0 = torch.tensor(state,dtype=torch.float)
        with torch.no_grad():
            prediction = self.model(state0)
        action_array = [0 for _ in range(ACTION_STATES)]
        action_array[int(torch.argmax(prediction).item())] = 1
        return action_array

    # flap or not, move, and find out what happened with the PIPES that were in front
    def play_step(self, action, pipes):
        if action == [1,0]:
            self.flap()
        self.update()
        self.n_moves += 1
        reward = 0
        if self.has_crashed(pipes):
            self.isDead = True
            reward = -REWARD
        elif pipes.is_behind(self.hitbox):
            self.score += 1
            reward = REWARD
        return reward, self.isDead, self.score
        

# DD. WALL
# wall = Wall()
# interp. a game object optimized to work as a wall:
class Wall(GameObject):
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "wall", img_path, scale_factor)
        
# DD. PIPES
# pipes = Pipes(top: WALL, bottom: WALL, x)
# interp. a pair of pipes with a gap between them, where:
# - top, bottom: the two game objects. The top pipe is placed first, and the bottom one follows it
# - x: center of both pipes
# - gap: pixels between the end of the top pipe and the beginning of the bottom one
# Invariant: top.x == bottom.x == x, and bottom_start() - top_end() == gap
class Pipes():
    def __init__(self, top, bottom, x):
        self.top = top
        self.bottom = bottom
        self.place(x)

    # FD. place()
    # Signature: float -> None
    # purp. put the pair at x, with a random gap at a random height
    # Algorithm:
    #   choose the size of the gap
    #   choose where the top pipe ends, so that at least MIN_PIPE pixels of each pipe can be seen
    #   the bottom pipe begins one gap below
    def place(self, x):
        self.gap = random.randint(*GAP_RANGE)
        top_end = random.randint(MIN_PIPE, SCREEN[1] - MIN_PIPE - self.gap)
        self.top.y = top_end - self.top.rect.height/2 # y is the center of a game object
        self.bottom.y = top_end + self.gap + self.bottom.rect.height/2
        self.move_to(x)

    # FD. move_to()
    # Signature: float -> None
    # purp. move both pipes to x, at the same height as before
    def move_to(self, x):
        self.x = x
        for pipe in (self.top, self.bottom):
            pipe.x = x
            pipe.updateRect()

    # y where the gap begins
    def top_end(self):
        return self.top.y + self.top.rect.height/2

    # y where the gap ends
    def bottom_start(self):
        return self.bottom.y - self.bottom.rect.height/2

    # x of the right side of the pair
    def right(self):
        return max(self.top.rect.right, self.bottom.rect.right)

    # FD. is_touching()
    # Signature: pygame.Rect -> bool
    # purp. is any of the two pipes touching this hitbox?
    def is_touching(self, hitbox):
        return self.top.rect.colliderect(hitbox) or self.bottom.rect.colliderect(hitbox)

    # FD. is_behind()
    # Signature: pygame.Rect -> bool
    # purp. did this hitbox leave the pair completely behind?
    def is_behind(self, hitbox):
        return self.right() < hitbox.left

    def draw(self, display):
        self.top.draw(display)
        self.bottom.draw(display)


# DD. FOOD
# food = Food()
# interp. a game object optimized to work as food:
class Food(GameObject):
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "food", img_path, scale_factor)

# DD. ENEMY
# enemy = Enemy()
# interp. a game object optimized to work as food:
class Enemy(GameObject):
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "enemy", img_path, scale_factor)



# DD. GAME_MANAGER
# game = GameManager()
# interp. main container for our game in pygame
class GameManager():
    def __init__(self):
        self.display = pygame.display.set_mode(SCREEN)
        self.clock = pygame.time.Clock()
        self.n_games = 0
        self.record = 0
        self.agents=[]
        self.go_agent_0 = Agent([139, 229],0,"agent",r"./images/0_32.png",abs(1.9487));self.agents.append(self.go_agent_0)
        
        self.reset()
    
    # a new game: the birds go back to their place, and there are new PIPES
    def reset(self):
        self.pipes=[]
        for i in range(N_PIPES):
            top = Wall((0,0),0,"wall",r"./images/pipe_2_32.png",PIPE_SCALE)
            bottom = Wall((0,0),0,"wall",r"./images/pipe_1_32.png",PIPE_SCALE)
            self.pipes.append(Pipes(top, bottom, FIRST_PIPES_X + i*PIPES_SPACING))
        for agent in self.agents:
            agent.reset()

    # FD. move_pipes()
    # Signature: None -> None
    # purp. move every pair to the left. A pair that leaves the screen goes to the end of the line, with a new gap
    def move_pipes(self):
        for pipes in self.pipes:
            pipes.move_to(pipes.x - PIPES_SPEED)
        for pipes in self.pipes:
            if pipes.right() < 0:
                pipes.place(pipes.x + N_PIPES*PIPES_SPACING)

    # FD. next_pipes()
    # Signature: AGENT -> PIPES
    # purp. the closest pair that the bird hasn't left behind
    def next_pipes(self, agent):
        ahead = [pipes for pipes in self.pipes if not pipes.is_behind(agent.hitbox)]
        return min(ahead, key=lambda pipes: pipes.x)
        
    def draw(self):
        self.display.fill("#1e1e1e")
        for go in self.pipes + self.agents: # the birds are the last, so they are in front
            go.draw(self.display)
        pygame.display.flip()

    def update(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit #close the program without errors
            # press S to save what each agent has learned, inside the folder "model"
            if event.type == pygame.KEYDOWN and event.key == pygame.K_s:
                for idx, agent in enumerate(self.agents):
                    agent.model.save(f"agent_{idx}.pth")
        # every bird that is alive looks at the world, and decides
        decisions = []
        for agent in self.agents:
            if not agent.isDead:
                pipes = self.next_pipes(agent)
                previous_env = agent.get_state(pipes)
                decisions.append((agent, pipes, previous_env, agent.get_action(previous_env)))

        # the world moves
        self.move_pipes()

        # the birds move, and learn from what happened
        for agent, pipes, previous_env, new_move in decisions:
            reward, done, score = agent.play_step(new_move, pipes)
            new_env = agent.get_state(self.next_pipes(agent))
            agent.remember(previous_env, new_move, reward, new_env, done)
            agent.train_from_memory()
            if score > self.record:
                self.record = score
            if reward != 0:
                self.show_score(agent)

        # if every bird crashed, then the game is over
        if all(agent.isDead for agent in self.agents):
            self.n_games += 1
            for agent in self.agents:
                agent.n_games += 1
            self.reset()

    # FD. show_score()
    # Signature: AGENT -> None
    # purp. write the score of a bird in the title of the window
    def show_score(self, agent):
        doing = "learning" if agent.is_learning() else "playing"
        pygame.display.set_caption(f"Flappy Bird | {doing} | game {self.n_games + 1} | score {agent.score} | record {self.record}")


gameManager = GameManager()
############### CODE ###################

while True:
    gameManager.draw()
    gameManager.update()
    gameManager.clock.tick(FPS)
    

        