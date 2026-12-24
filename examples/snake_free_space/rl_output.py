import pygame 
import os 
import numpy as np 
import torch
import random
from collections import deque
from Model import Linear_QNet, QTrainer
import math

os.chdir(os.path.dirname(os.path.abspath(__file__))) # look for the images next to this file, wherever it is run from

MAX_MEMORY = 100_000
BATCH_SIZE = 1000
LR = 0.001
WORLD_STATES = 10 # danger: left, ahead, right. Food: ahead, right, behind, left. Free space: left, ahead, right
ACTION_STATES = 3 # turn left, go straight, turn right
FPS = 0 # frames per second. 0 means no limit (fastest training); try 60 to watch your agent

# The world is a grid. A position in the game is a CELL, and pixels are only calculated to draw it
GRID = (20, 15) # columns, rows
CELL_SIZE = 32 # pixels on each side of a cell
SCREEN = (GRID[0]*CELL_SIZE, GRID[1]*CELL_SIZE) # the screen is as big as the grid
START_LENGTH = 3 # parts of the snake when a game begins, counting the head
PATIENCE = 100 # moves without food that the snake survives, for each part of its body
BODY_SPRITE = "./images/bp1_32.png"

# DD. CELL
# cell = (int, int)
# interp. a column and a row of the grid. (0,0) is the top left corner
# Invariant: inside the grid, 0 <= column < GRID[0] and 0 <= row < GRID[1]
cell0 = (0,0)
cell1 = (GRID[0]-1, GRID[1]-1) # bottom right corner

# DD. STEP
# step = (int, int)
# interp. the columns and rows that one move adds to a CELL
step0 = (1,0) # one column to the right
step1 = (0,-1) # one row up

# DD. DIRECTION
# direction = int, one of 0, 1, 2, 3
# interp. where the snake is going: an index of DIRECTIONS, the STEP of each way. Adding 1 turns right, and subtracting 1 turns left
direction0 = 0 # RIGHT
direction1 = 3 # UP
DIRECTIONS = [(1,0), (0,1), (-1,0), (0,-1)] # RIGHT, DOWN, LEFT, UP

# FD. is_inside()
# Signature: CELL -> bool
# purp. is the cell inside the grid?
def is_inside(cell):
    return 0 <= cell[0] < GRID[0] and 0 <= cell[1] < GRID[1]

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

    # place the object in a cell. The pixels x,y always come from the cell
    def set_cell(self, cell):
        self.cell = cell
        self.x = cell[0]*CELL_SIZE + CELL_SIZE//2
        self.y = cell[1]*CELL_SIZE + CELL_SIZE//2
        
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
    
    
# DD. BODY_PART
# bodyPart = BodyPart()
# interp. one piece of the snake, in one cell of the grid. The head is a body part with a different sprite
class BodyPart(GameObject):
    def __init__(self, cell, angle, img_path, scale_factor):
        super().__init__((0,0), angle, "agent", img_path, scale_factor)
        self.set_cell(cell)


# DD. AGENT
# agent = Agent()
# interp. a snake that learns, where:
# - body: [BODY_PART, ...], the head first. It is where the snake is. The x,y of the agent itself are not used
# - direction: DIRECTION where the head is going
# - hunger: number of moves since the last time it ate
class Agent(GameObject):
    def __init__(self, angle, object_type, img_path, scale_factor):
        super().__init__((0,0), angle, "agent", img_path, scale_factor)
        self.n_games = 0
        self.epsilon = 0 # randomness
        self.gamma = 0.96 # discount rate
        self.memory = deque(maxlen=MAX_MEMORY) # popleft()
        self.model = Linear_QNet(WORLD_STATES, 256, ACTION_STATES)
        self.trainer = QTrainer(self.model, lr=LR, gamma=self.gamma)
    
    # a new snake in the middle of the grid, with the body behind it
    def reset(self):
        super().reset()
        self.isDead = False
        self.score = 0
        self.hunger = 0
        self.direction = self.orig_angle//90
        column, row = GRID[0]//2, GRID[1]//2
        dx, dy = DIRECTIONS[self.direction]
        self.body = [BodyPart((column, row), self.orig_angle, self.image_path, self.orig_scale)]
        for i in range(1, START_LENGTH):
            self.body.append(BodyPart((column - i*dx, row - i*dy), 0, BODY_SPRITE, self.orig_scale))

    # draw the tail first, so the head is on top
    def draw(self, display):
        for part in reversed(self.body):
            part.draw(display)

    ############ THE BODY ############

    # FD. next_cell()
    # Signature: DIRECTION -> CELL
    # purp. the cell next to the head in a direction. It can be outside of the grid
    def next_cell(self, direction):
        column, row = self.body[0].cell
        dx, dy = DIRECTIONS[direction%4]
        return (column + dx, row + dy)

    # FD. is_danger()
    # Signature: CELL -> bool
    # purp. would the snake die there? The tail is safe, because it moves away at the same time
    def is_danger(self, cell):
        return not is_inside(cell) or cell in [part.cell for part in self.body[:-1]]

    # FD. move_to()
    # Signature: CELL -> None
    # purp. move the head to a cell, and every other part to the cell of the part ahead of it
    def move_to(self, cell):
        cells = [cell] + [part.cell for part in self.body[:-1]]
        for part, new_cell in zip(self.body, cells):
            part.set_cell(new_cell)

    # FD. grow()
    # Signature: CELL -> None
    # purp. add a part to the tail
    def grow(self, cell):
        self.body.append(BodyPart(cell, 0, BODY_SPRITE, self.orig_scale))

    ############ THE SENSES ############

    # FD. get_dangers()
    # Signature: None -> [int, int, int]
    # purp. is there danger to the LEFT, AHEAD and to the RIGHT of the head?
    def get_dangers(self):
        return [int(self.is_danger(self.next_cell(self.direction + turn))) for turn in (-1,0,1)]

    # FD. get_food()
    # Signature: FOOD -> [int, int, int, int]
    # purp. is the food AHEAD, to the RIGHT, BEHIND or to the LEFT of the head?
    # The food must be seen from the point of view of the snake, like the dangers. Otherwise it can't know where to turn
    def get_food(self, food):
        column, row = self.body[0].cell
        food_column, food_row = food.cell
        on_the_map = [food_column > column, food_row > row, food_column < column, food_row < row] # same order as DIRECTIONS
        return [int(on_the_map[(self.direction + turn)%4]) for turn in range(4)]

    # FD. count_reachable()
    # Signature: CELL -> int
    # purp. how many cells could the snake reach from this one, if its body stayed where it is now?
    # Algorithm (known as "flood fill", like water filling a room):
    #   if the cell is dangerous, no cell can be reached
    #   begin with a list of cells to visit that has only this cell
    #   while there are cells to visit:
    #       take one, and count it
    #       add its neighbours to the list, unless they are outside, part of the body, or already seen
    def count_reachable(self, cell):
        if self.is_danger(cell):
            return 0
        seen = {part.cell for part in self.body[:-1]} # the body can't be crossed. The tail is about to move
        seen.add(cell)
        to_visit = [cell]
        count = 0
        while to_visit:
            column, row = to_visit.pop()
            count += 1
            for dx, dy in DIRECTIONS:
                neighbour = (column + dx, row + dy)
                if is_inside(neighbour) and neighbour not in seen:
                    seen.add(neighbour)
                    to_visit.append(neighbour)
        return count

    # FD. get_free_space()
    # Signature: None -> [float, float, float]
    # purp. which part of the free cells can still be reached after going LEFT, AHEAD or RIGHT?
    # From 0 (there is no way) to 1 (all of them). A low number means that the snake is about to trap itself
    def get_free_space(self):
        free_cells = GRID[0]*GRID[1] - len(self.body) + 1 # the cell of the tail counts as free
        return [self.count_reachable(self.next_cell(self.direction + turn))/free_cells for turn in (-1,0,1)]

    ############ THE BRAIN ############

    # get a numerical interpretation of the agent's state in the world
    def get_state(self, food):
        state = self.get_dangers() + self.get_food(food) + self.get_free_space()
        return np.array(state, dtype=float)

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done)) # popleft if MAX_MEMORY is reached

    def train_long_memory(self):
        if len(self.memory) > BATCH_SIZE:
            mini_sample = random.sample(self.memory, BATCH_SIZE) # list of tuples
        else:
            mini_sample = self.memory

        states, actions, rewards, next_states, dones = zip(*mini_sample)
        self.trainer.train_step(states, actions, rewards, next_states, dones)
        #for state, action, reward, nexrt_state, done in mini_sample:
        #    self.trainer.train_step(state, action, reward, next_state, done)

    def train_short_memory(self, state, action, reward, next_state, done):
        self.trainer.train_step(state, action, reward, next_state, done)

    def get_action(self, state):
        # random moves: tradeoff exploration / exploitation
        self.epsilon = 120 - self.n_games
        action_array = [0 for _ in range(ACTION_STATES)]
        if random.randint(0, 200) < self.epsilon:
            idx_ = random.randint(0, ACTION_STATES-1)
            action_array[idx_] = 1
            return action_array
        else:
            state0 = torch.tensor(state,dtype=torch.float)
            prediction = self.model(state0)
            actionIdx = int(torch.argmax(prediction).item())
            action_array[actionIdx] = 1
            # print(actionIdx)
            return action_array

    # turn, move, and find out what happens. The action is [1,0,0] left, [0,1,0] straight or [0,0,1] right
    def play_step(self, action, food):
        turn = action.index(1) - 1 # -1 left, 0 straight, 1 right
        self.direction = (self.direction + turn)%4
        self.body[0].turn(90*turn)
        self.hunger += 1
        cell = self.next_cell(self.direction)
        reward = 0
        if self.is_danger(cell) or self.hunger > PATIENCE*len(self.body):
            self.isDead = True
            reward = -10
        else:
            tail = self.body[-1].cell
            self.move_to(cell)
            if cell == food.cell:
                self.grow(tail)
                self.hunger = 0
                self.score += 1
                reward = 10
        return reward, self.isDead, self.score
        

# DD. WALL
# wall = Wall()
# interp. a game object optimized to work as a wall:
class Wall(GameObject):
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "wall", img_path, scale_factor)
        
# DD. FOOD
# food = Food()
# interp. a game object optimized to work as food:
class Food(GameObject):
    def __init__(self, angle, object_type, img_path, scale_factor):
        super().__init__((0,0), angle, "food", img_path, scale_factor)
        self.set_cell(cell0) # for now: the game manager moves it to a random free cell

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
        self.go_agent_0 = Agent(0,"agent",r"./images/head_32.png",abs(1.331));self.agents.append(self.go_agent_0)
        self.enemies=[]
        self.static_game_objects = [self.agents,self.enemies]
        
        self.reset()
    
    def reset(self):
        self.score = 0
        self.timer = 0
        self.resetTimer = 1_000
        self.walls=[]
        self.foods=[]
        self.go_food_0 = Food(0,"food",r"./images/fd_32.png",abs(1.331));self.foods.append(self.go_food_0)
        self.all_game_objects = self.static_game_objects + [self.walls,self.foods]
 
        for logo in self.all_game_objects:
            for go in logo:
                go.reset()
        for food in self.foods:
            self.place_food(food)

    # FD. place_food()
    # Signature: FOOD -> None
    # purp. move the food to a random cell without a snake or other food
    def place_food(self, food):
        taken = [part.cell for agent in self.agents for part in agent.body] + [other.cell for other in self.foods]
        free = [(column,row) for column in range(GRID[0]) for row in range(GRID[1]) if (column,row) not in taken]
        if free: # there is no free cell if the snake fills the whole grid
            food.set_cell(random.choice(free))

    # FD. closest_food()
    # Signature: AGENT -> FOOD
    # purp. the food that takes fewer moves to reach
    def closest_food(self, agent):
        column, row = agent.body[0].cell
        return min(self.foods, key=lambda food: abs(food.cell[0]-column) + abs(food.cell[1]-row))

    def draw(self):
        self.display.fill("#1e1e1e")
        for logo in gameManager.all_game_objects:
            for go in logo:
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
            if not agent.isDead:
                # get numerical interpretation of environment
                food = self.closest_food(agent)
                previous_env = agent.get_state(food)
                # use model to predict a move
                new_move = agent.get_action(previous_env)
                # apply the move
                reward, done, score = agent.play_step(new_move, food)
                # the world reacts: if the food was eaten, there is new food somewhere else
                if reward > 0:
                    self.place_food(food)
                self.score = max(self.score, score)
                # get new state from applied move
                new_env = agent.get_state(self.closest_food(agent))
                # train short memory
                agent.train_short_memory(previous_env, new_move, reward, new_env, done)
                # add results to memory
                agent.remember(previous_env, new_move, reward, new_env, done)
            
        # if the game is out of agents, then game is over. Reset the game and train long memory
        agents_alive = sum([1 for agent in self.agents if not agent.isDead])
        if agents_alive == 0:
            self.n_games += 1
            self.record = max(self.record, self.score)
            pygame.display.set_caption(f"Snake with free space | game {self.n_games} | last score {self.score} | record {self.record}")
            self.reset()
            for agent in self.agents:
                agent.n_games += 1
                agent.train_long_memory()

    


    
gameManager = GameManager()
############### CODE ###################

while True:
    gameManager.draw()
    gameManager.update()
    gameManager.clock.tick(FPS)
    

        