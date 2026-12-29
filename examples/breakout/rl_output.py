import pygame 
import os 
import numpy as np 
import torch
import random
from collections import deque
from Model import Linear_QNet, QTrainer
import math

os.chdir(os.path.dirname(os.path.abspath(__file__))) # look for the images next to this file, wherever it is run from

# THE BLOCKS. They decide how wide the screen is
# The color of a block is its strength: the first sprite is a block of strength 1, the base color
BLOCK_SPRITES = ["./images/128_block_green_32.png", "./images/128_block_orange_32.png",
                 "./images/128_block_red_32.png", "./images/128_block_teal_32.png"]
BLOCK_IMAGES = [pygame.image.load(path) for path in BLOCK_SPRITES]
BLOCK_SIZE = BLOCK_IMAGES[0].get_size() # (width, height) in pixels
COLUMNS = 10
ROW_STRENGTHS = [4, 3, 2, 1] # one number for each row, from the top. Every block in a row begins with the same strength
GRID_TOP = 40 # pixels above the first row, so the ball can go over the blocks
SCREEN = (COLUMNS*BLOCK_SIZE[0], 480)

# THE BALL AND THE PADDLE. All the speeds are in pixels per frame
BALL_SPEED = 6 # it never changes, only the direction does
BALL_STEP = 3 # the ball moves in steps of this size or less, so it can't jump through anything
BALL_START = (SCREEN[0]//2, 271)
PADDLE_SPEED = 8
PADDLE_Y = SCREEN[1] - 27
MAX_ANGLE = 60 # degrees. The ball leaves the end of the paddle with this angle, and the center with 0 (straight up)
BORED_RETURNS = 3 # after this many returns without hitting a block, the ball bounces with a random change
BORED_ANGLE = 20 # degrees, the biggest random change. Without it, the ball could repeat the same path forever

# LEARNING
MAX_MEMORY = 100_000
BATCH_SIZE = 64 # small batches, many times (see TRAIN_EVERY)
LR = 0.0005 # at the beginning. It fades while the paddle learns (see train_from_memory)
WORLD_STATES = 5 # x of the paddle, x and y of the ball, and its direction in x and y
ACTION_STATES = 3 # left, stay, right
DECIDE_EVERY = 4 # frames. The paddle decides, and does the same during this many frames. One frame changes almost nothing,
# so with a decision in every frame it's hard to know which one was good. A "move" is one of these decisions
EXPLORE_MOVES = 30_000 # the random moves disappear little by little during these moves
TRAIN_EVERY = 2 # moves between two training steps
LEARN_MOVES = 60_000 # after these moves, the paddle stops learning and only plays
REWARD_RETURN = 1 # for hitting the ball with the paddle
REWARD_LOST = -1 # for losing the ball
# There is no reward for hitting a block. It comes long after the move that caused it, and it made the paddle worse
FPS = 0 # frames per second. 0 means no limit (fastest training); try 60 to watch your agent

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
# interp. a paddle that learns, where:
# - y never changes. The paddle only goes left and right, inside the screen
# - score: number of times that the ball hit a block in this game
# - isDead: did it lose the ball?
# - previous_env, move, reward: what it saw in its last decision, what it decided, and the reward since then
class Agent(GameObject):
    def __init__(self, angle, object_type, img_path, scale_factor):
        super().__init__((SCREEN[0]//2, PADDLE_Y), angle, "agent", img_path, scale_factor)
        self.n_games = 0
        self.n_moves = 0 # in its whole life
        self.epsilon = 0 # randomness
        self.gamma = 0.99 # discount rate. High, because the ball takes many frames to come back
        self.memory = deque(maxlen=MAX_MEMORY) # popleft()
        self.model = Linear_QNet(WORLD_STATES, 256, ACTION_STATES)
        self.trainer = QTrainer(self.model, lr=LR, gamma=self.gamma)
    
    def reset(self):
        super().reset()
        self.isDead = False
        self.score = 0
        self.reward = 0

    ############ THE SENSES ############

    # FD. get_state()
    # Signature: BALL -> state
    # purp. what the paddle knows. Every number is between -1 and 1:
    # - where it is, from the left side of the screen to the right
    # - how far the ball is to its right (negative: to its left), and how far down the screen
    # - where the ball is going
    def get_state(self, ball):
        state = [2*self.x/SCREEN[0] - 1,
                 (ball.x - self.x)/SCREEN[0],
                 ball.y/SCREEN[1],
                 ball.dx/BALL_SPEED,
                 ball.dy/BALL_SPEED]
        return np.array(state, dtype=float)

    # FD. feel()
    # Signature: EVENTS -> (reward, done, score)
    # purp. was what just happened to the ball good or bad?
    def feel(self, events):
        self.score += events.count("block")
        self.isDead = "lost" in events
        reward = REWARD_RETURN*events.count("return") + REWARD_LOST*events.count("lost")
        return reward, self.isDead, self.score

    ############ THE BRAIN ############

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done)) # popleft if MAX_MEMORY is reached

    def is_learning(self):
        return self.n_moves < LEARN_MOVES

    # learn from a few memories, chosen at random. It happens during the game, because a good paddle plays very long games
    # The learning rate fades: big changes at the beginning, and small ones when the paddle is already good, or it forgets
    def train_from_memory(self):
        if self.is_learning() and self.n_moves % TRAIN_EVERY == 0 and len(self.memory) > BATCH_SIZE:
            mini_sample = random.sample(self.memory, BATCH_SIZE) # list of tuples
            states, actions, rewards, next_states, dones = zip(*mini_sample)
            self.trainer.set_learning_rate(LR*(1 - self.n_moves/LEARN_MOVES))
            self.trainer.train_step(states, actions, rewards, next_states, dones)

    def get_action(self, state):
        # random moves: tradeoff exploration / exploitation
        self.epsilon = max(0, 1 - self.n_moves/EXPLORE_MOVES)
        action_array = [0 for _ in range(ACTION_STATES)]
        if random.random() < self.epsilon:
            action_array[random.randint(0, ACTION_STATES-1)] = 1
            return action_array
        state0 = torch.tensor(state,dtype=torch.float)
        with torch.no_grad():
            prediction = self.model(state0)
        action_array[int(torch.argmax(prediction).item())] = 1
        return action_array

    # FD. decide()
    # Signature: BALL -> None
    # purp. look at the ball, and choose the move for the next DECIDE_EVERY frames
    def decide(self, ball):
        self.previous_env = self.get_state(ball)
        self.move = self.get_action(self.previous_env)
        self.reward = 0
        self.n_moves += 1

    # FD. learn()
    # Signature: (BALL, bool) -> None
    # purp. remember how the last decision ended, and learn. done: is the game over?
    def learn(self, ball, done):
        self.remember(self.previous_env, self.move, self.reward, self.get_state(ball), done)
        self.train_from_memory()

    # move one frame. The action is [1,0,0] left, [0,1,0] stay or [0,0,1] right. What happens to the ball is the job of the GAME_MANAGER
    def play_step(self, action):
        side = action.index(1) - 1 # -1 left, 0 stay, 1 right
        half = self.rect.width/2
        self.x = min(max(self.x + side*PADDLE_SPEED, half), SCREEN[0] - half)
        self.updateRect()
        

# DD. WALL
# wall = Wall()
# interp. a game object optimized to work as a wall:
class Wall(GameObject):
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "wall", img_path, scale_factor)
        
# DD. BLOCK
# block = Block(column, row, strength)
# interp. a wall that breaks, where:
# - column, row: its place in the GRID. It never changes
# - strength: int in [0, len(BLOCK_SPRITES)], the hits that it can still take. 0 means that it's broken:
#   it stays in the GRID, but it can't be seen or hit
# The color always comes from the strength (see update_sprite)
class Block(Wall):
    def __init__(self, column, row, strength):
        width, height = BLOCK_SIZE
        position = (column*width + width//2, GRID_TOP + row*height + height//2)
        super().__init__(position, 0, "wall", BLOCK_SPRITES[strength-1], 1)
        self.column = column
        self.row = row
        self.strength = strength
        self.update_sprite()

    def is_broken(self):
        return self.strength == 0

    # FD. take_hit()
    # Signature: None -> None
    # purp. lose one point of strength, and show it
    def take_hit(self):
        self.strength -= 1
        self.update_sprite()

    def update_sprite(self):
        if not self.is_broken():
            self.orig_image = BLOCK_IMAGES[self.strength-1]
            self.updateImage()

    def draw(self, display):
        if not self.is_broken():
            super().draw(display)


# DD. ROW
# row = [BLOCK, ...]
# interp. COLUMNS blocks next to each other. row[i] is always the block in column i, broken or not

# DD. GRID
# grid = [ROW, ...]
# interp. every block of the game. grid[0] is the row at the top

# FD. make_grid()
# Signature: None -> GRID
# purp. a new GRID, with one ROW for each number in ROW_STRENGTHS
def make_grid():
    return [[Block(column, row, strength) for column in range(COLUMNS)] for row, strength in enumerate(ROW_STRENGTHS)]

# FD. standing_blocks()
# Signature: GRID -> [BLOCK, ...]
# purp. the blocks that aren't broken
def standing_blocks(grid):
    return [block for row in grid for block in row if not block.is_broken()]


# DD. BALL
# ball = Ball()
# interp. a circle that bounces, where:
# - x, y: its center
# - dx, dy: where it goes in each frame. Together they are always as long as BALL_SPEED
# - radius: pixels. The collisions use it, and not the rect
# - bored: number of returns since the last time that it hit a block
class Ball(GameObject):
    def __init__(self, angle, object_type, img_path, scale_factor):
        super().__init__(BALL_START, angle, "food", img_path, scale_factor)
        self.radius = self.image.get_width()/2
        self.reset()

    # it begins falling in a random direction
    def reset(self):
        super().reset()
        self.bored = 0
        self.set_direction(180 + random.uniform(-45, 45))

    # FD. set_direction()
    # Signature: float -> None
    # purp. go in a direction, in degrees: 0 is up, 90 is right and 180 is down
    def set_direction(self, degrees):
        self.dx = BALL_SPEED*math.sin(math.radians(degrees))
        self.dy = -BALL_SPEED*math.cos(math.radians(degrees))

    # FD. offset_from()
    # Signature: pygame.Rect -> (float, float)
    # purp. how far the center of the ball is from the closest point of a rect
    def offset_from(self, rect):
        closest_x = min(max(self.x, rect.left), rect.right)
        closest_y = min(max(self.y, rect.top), rect.bottom)
        return self.x - closest_x, self.y - closest_y

    # FD. distance_to()
    # Signature: pygame.Rect -> float
    # purp. pixels between the center of the ball and the closest point of a rect
    def distance_to(self, rect):
        return math.hypot(*self.offset_from(rect))

    def is_touching(self, rect):
        return self.distance_to(rect) < self.radius

    # FD. bounce_off()
    # Signature: pygame.Rect -> None
    # purp. go away from a rect. If the closest point is more to one side, change dx. Otherwise, change dy
    def bounce_off(self, rect):
        offset_x, offset_y = self.offset_from(rect)
        if abs(offset_x) > abs(offset_y):
            self.dx = math.copysign(self.dx, offset_x)
        else:
            self.dy = math.copysign(self.dy, offset_y)

    # the left, right and top edges of the screen
    def bounce_off_edges(self):
        if self.x < self.radius:
            self.dx = abs(self.dx)
        if self.x > SCREEN[0] - self.radius:
            self.dx = -abs(self.dx)
        if self.y < self.radius:
            self.dy = abs(self.dy)

    # FD. bounce_off_paddle()
    # Signature: AGENT -> None
    # purp. go up. The place where the ball lands decides the direction: the paddle can aim
    def bounce_off_paddle(self, paddle):
        place = (self.x - paddle.x)/(paddle.rect.width/2 + self.radius) # from -1, the left end, to 1, the right end
        degrees = MAX_ANGLE*place
        self.bored += 1
        if self.bored > BORED_RETURNS:
            degrees += random.uniform(-BORED_ANGLE, BORED_ANGLE)
        self.set_direction(min(max(degrees, -MAX_ANGLE), MAX_ANGLE))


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
        self.n_wins = 0 # games without any block left
        self.record = 0
        self.agents=[]
        self.go_agent_0 = Agent(0,"agent",r"./images/128_bar_32.png",abs(3.0452));self.agents.append(self.go_agent_0)
        self.ball = Ball(0,"food",r"./images/128_ball_32.png",abs(0.5846))
        
        self.reset()
    
    def reset(self):
        self.frame = 0 # frames since the game began
        self.grid = make_grid()
        self.ball.reset()
        for agent in self.agents:
            agent.reset()

    # FD. hasWon()
    # Signature: None -> bool
    # purp. is every block broken?
    def hasWon(self):
        return not standing_blocks(self.grid)

    # DD. EVENTS
    # events = [str, ...]
    # interp. what happened to the ball in one frame, in order: "block", "return" (it hit the paddle) or "lost"

    # FD. move_ball()
    # Signature: AGENT -> EVENTS
    # purp. move the ball one frame, and everything that happens because of it
    # Algorithm:
    #   divide the frame in small steps. After each one:
    #       bounce off the edges of the screen
    #       hit the closest block, if the ball is touching any. Only one, or it would bounce twice and go through
    #       bounce off the paddle, only when falling
    #       stop if the ball left through the bottom
    def move_ball(self, paddle):
        events = []
        ball = self.ball
        n_steps = math.ceil(BALL_SPEED/BALL_STEP)
        for _ in range(n_steps):
            ball.x += ball.dx/n_steps
            ball.y += ball.dy/n_steps
            ball.bounce_off_edges()
            touching = [block for block in standing_blocks(self.grid) if ball.is_touching(block.rect)]
            if touching:
                block = min(touching, key=lambda block: ball.distance_to(block.rect))
                ball.bounce_off(block.rect)
                block.take_hit()
                ball.bored = 0
                events.append("block")
            if ball.dy > 0 and ball.is_touching(paddle.rect):
                ball.bounce_off_paddle(paddle)
                events.append("return")
            if ball.y > SCREEN[1] + ball.radius:
                events.append("lost")
                break
        return events
        
    def draw(self):
        self.display.fill("#1e1e1e")
        for row in self.grid:
            for block in row:
                block.draw(self.display)
        for go in self.agents + [self.ball]:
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
        for agent in self.agents:
            if self.frame % DECIDE_EVERY == 0:
                agent.decide(self.ball)
            # the paddle moves, and then the ball does
            agent.play_step(agent.move)
            events = self.move_ball(agent)
            reward, done, score = agent.feel(events)
            agent.reward += reward
            done = done or self.hasWon()
            # before the next decision, learn from the last one
            if done or (self.frame + 1) % DECIDE_EVERY == 0:
                agent.learn(self.ball, done)
            if events:
                self.record = max(self.record, score)
                self.show_score(agent)
            if done:
                self.finish_game()
            else:
                self.frame += 1

    # FD. finish_game()
    # Signature: None -> None
    # purp. count the result of a game, and begin another one
    def finish_game(self):
        self.n_games += 1
        if self.hasWon():
            self.n_wins += 1
        for agent in self.agents:
            agent.n_games += 1
        self.reset()

    # FD. show_score()
    # Signature: AGENT -> None
    # purp. write the score of a paddle in the title of the window
    def show_score(self, agent):
        doing = "learning" if agent.is_learning() else "playing"
        pygame.display.set_caption(f"Breakout | {doing} | game {self.n_games + 1} | score {agent.score} of {sum(ROW_STRENGTHS)*COLUMNS} | record {self.record} | wins {self.n_wins}")


gameManager = GameManager()
############### CODE ###################

while True:
    gameManager.draw()
    gameManager.update()
    gameManager.clock.tick(FPS)
    

        