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
LR = 0.0005
WORLD_STATES = 13 # danger: left, ahead, right. Food: ahead, right, behind, left. Free space: left, ahead, right. Way out: left, ahead, right
ACTION_STATES = 3 # turn left, go straight, turn right
FPS = 0 # frames per second. 0 means no limit (fastest training); try 60 to watch your agent

# The world is a grid. A position in the game is a CELL, and pixels are only calculated to draw it
CELL_SIZE = 32
GRID = (SCREEN[0]//CELL_SIZE, SCREEN[1]//CELL_SIZE) # 20 columns, 15 rows

# The snake goes to SCHOOL first: it learns in a small grid, where a snake is long very soon. Then it plays in the
# whole GRID with what it learned. It works because every sense is a yes/no or a fraction, so none depends on the size
SCHOOL_GRID = (8, 6)
SCHOOL_MOVES = 40_000 # moves before it leaves school
EXPLORE_MOVES = 16_000 # the random moves disappear little by little during these moves
TRAIN_EVERY = 2 # moves between two training steps
START_LENGTH = 3 # parts of the snake when a game begins, counting the head
PATIENCE = 100 # moves without food that the snake survives, for each part of its body
SCHOOL_PATIENCE = 4*SCHOOL_GRID[0]*SCHOOL_GRID[1] # the same in school. It is short, so no time is lost in circles
WIN_PAUSE = 2000 # milliseconds to admire a full board
BODY_SPRITE = "./images/bp1_32.png"

# DD. CELL
# cell = (int, int)
# interp. a column and a row of the grid. (0,0) is the top left corner
# Invariant: inside the grid, 0 <= column < GRID[0] and 0 <= row < GRID[1]
cell0 = (0,0)
cell1 = (GRID[0]-1, GRID[1]-1) # bottom right corner

# DD. DIRECTION
# direction = int, one of 0, 1, 2, 3
# interp. where the snake is going: an index of DIRECTIONS. Adding 1 turns right, and subtracting 1 turns left
DIRECTIONS = [(1,0), (0,1), (-1,0), (0,-1)] # RIGHT, DOWN, LEFT, UP

# FD. cell_at()
# Signature: (x, y) -> CELL
# purp. find the cell that contains a pixel
def cell_at(position):
    return (int(position[0]//CELL_SIZE), int(position[1]//CELL_SIZE))

# FD. is_inside()
# Signature: (CELL, (int, int)) -> bool
# purp. is the cell inside a grid with these columns and rows?
def is_inside(cell, grid):
    return 0 <= cell[0] < grid[0] and 0 <= cell[1] < grid[1]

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
# - grid: (columns, rows) of the world where it lives now: SCHOOL_GRID or GRID
# - n_moves: number of moves in its whole life. It decides when to leave school
class Agent(GameObject):
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "agent", img_path, scale_factor)
        self.n_games = 0
        self.epsilon = 0 # randomness
        self.gamma = 0.99 # discount rate. High, because in a long game the consequences come much later
        self.grid = SCHOOL_GRID
        self.n_moves = 0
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
        self.hasWon = False
        if not self.in_school():
            self.grid = GRID
        column, row = self.grid[0]//2, self.grid[1]//2
        dx, dy = DIRECTIONS[self.direction]
        self.body = [BodyPart((column, row), self.orig_angle, self.image_path, self.orig_scale)]
        for i in range(1, START_LENGTH):
            self.body.append(BodyPart((column - i*dx, row - i*dy), 0, BODY_SPRITE, self.orig_scale))

    # draw the tail first, so the head is on top
    def draw(self, display):
        for part in reversed(self.body):
            part.draw(display)

    # FD. in_school()
    # Signature: None -> bool
    # purp. is the snake still learning?
    def in_school(self):
        return self.n_moves < SCHOOL_MOVES

    # FD. n_cells()
    # Signature: None -> int
    # purp. number of cells of the world where it lives now
    def n_cells(self):
        return self.grid[0]*self.grid[1]

    # FD. is_starving()
    # Signature: None -> bool
    # purp. has it spent too long without food?
    def is_starving(self):
        if self.grid == SCHOOL_GRID:
            return self.hunger > SCHOOL_PATIENCE
        return self.hunger > PATIENCE*len(self.body)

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
        return not is_inside(cell, self.grid) or cell in [part.cell for part in self.body[:-1]]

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

    # FD. get_reachable()
    # Signature: (CELL, set of CELL) -> set of CELL
    # purp. which cells could the snake reach from this one, without crossing the blocked ones?
    # Algorithm (known as "flood fill", like water filling a room):
    #   begin with a list of cells to visit that has only this cell
    #   while there are cells to visit:
    #       take one, and add its neighbours to the list, unless they are outside, blocked, or already seen
    def get_reachable(self, cell, blocked):
        seen = {cell}
        to_visit = [cell]
        while to_visit:
            column, row = to_visit.pop()
            for dx, dy in DIRECTIONS:
                neighbour = (column + dx, row + dy)
                if is_inside(neighbour, self.grid) and neighbour not in blocked and neighbour not in seen:
                    seen.add(neighbour)
                    to_visit.append(neighbour)
        return seen

    # FD. look_ahead()
    # Signature: (DIRECTION, FOOD) -> (float, int)
    # purp. imagine a move, and answer two questions about the snake after it:
    # - free space: which part of the free cells could it reach? From 0 (none) to 1 (all of them)
    # - way out: could it reach its own tail? The tail always moves away, so a snake that can follow it isn't trapped
    def look_ahead(self, direction, food):
        cell = self.next_cell(direction)
        if self.is_danger(cell):
            return 0, 0
        body = [part.cell for part in self.body]
        if cell != food.cell:
            body.pop() # the tail moves away, unless the snake eats and grows
        tail = body[-1]
        reachable = self.get_reachable(cell, set(body[:-1]))
        way_out = tail in reachable or len(body) + 1 == self.n_cells() # a full board needs no way out
        free_cells = self.n_cells() - len(self.body) + 1
        return len(reachable - {tail})/free_cells, int(way_out)

    ############ THE BRAIN ############

    # get a numerical interpretation of the agent's state in the world
    def get_state(self, food):
        futures = [self.look_ahead(self.direction + turn, food) for turn in (-1,0,1)]
        free_space = [space for space, way_out in futures]
        ways_out = [way_out for space, way_out in futures]
        state = self.get_dangers() + self.get_food(food) + free_space + ways_out
        return np.array(state, dtype=float)

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done)) # popleft if MAX_MEMORY is reached

    # learn from a few memories, chosen at random. In this example it happens during the game, and not at the end of it:
    # games are so long that waiting would waste most of what happened
    def train_from_memory(self):
        if self.in_school() and self.n_moves % TRAIN_EVERY == 0 and len(self.memory) > BATCH_SIZE:
            mini_sample = random.sample(self.memory, BATCH_SIZE) # list of tuples
            states, actions, rewards, next_states, dones = zip(*mini_sample)
            self.trainer.train_step(states, actions, rewards, next_states, dones)

    # FD. get_safe_actions()
    # Signature: state -> [int, ...]
    # purp. the actions (0 left, 1 straight, 2 right) that the snake is allowed to choose from
    # This is a RULE written by us, not something the snake learned: never lose the way out.
    # Algorithm:
    #   the moves that keep a way out, if there are any
    #   otherwise, of the moves that don't kill, the one with most free space
    #   otherwise all of them, because nothing can save it
    def get_safe_actions(self, state):
        dangers, free_space, ways_out = state[0:3], state[7:10], state[10:13]
        safe = [i for i in range(ACTION_STATES) if ways_out[i]]
        if safe:
            return safe
        alive = [i for i in range(ACTION_STATES) if not dangers[i]]
        if alive:
            return [max(alive, key=lambda i: free_space[i])]
        return list(range(ACTION_STATES))

    # FD. get_epsilon()
    # Signature: None -> float
    # purp. the probability of a random move, from 0 to 1
    # - In school it goes down little by little, from 1 to 0.01
    # - Always: a snake without food for a long time is going in circles. It becomes restless, up to 0.5, to break them
    def get_epsilon(self):
        exploring = max(0.01, 1 - self.n_moves/EXPLORE_MOVES) if self.in_school() else 0
        restless = min(0.5, max(0, 0.1*(self.hunger/(2*self.n_cells()) - 1)))
        return max(exploring, restless)

    def get_action(self, state):
        # random moves: tradeoff exploration / exploitation
        self.epsilon = self.get_epsilon()
        safe_actions = self.get_safe_actions(state)
        if random.random() < self.epsilon:
            actionIdx = random.choice(safe_actions)
        else:
            state0 = torch.tensor(state,dtype=torch.float)
            with torch.no_grad():
                prediction = self.model(state0).tolist()
            actionIdx = max(safe_actions, key=lambda i: prediction[i])
        action_array = [0 for _ in range(ACTION_STATES)]
        action_array[actionIdx] = 1
        return action_array

    # turn, move, and find out what happens. The action is [1,0,0] left, [0,1,0] straight or [0,0,1] right
    def play_step(self, action, food):
        turn = action.index(1) - 1 # -1 left, 0 straight, 1 right
        self.direction = (self.direction + turn)%4
        self.body[0].turn(90*turn)
        self.hunger += 1
        self.n_moves += 1
        cell = self.next_cell(self.direction)
        reward = 0
        if self.is_danger(cell) or self.is_starving():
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
                if len(self.body) == self.n_cells(): # no free cells left: the game is finished!
                    self.hasWon = True
        return reward, self.isDead or self.hasWon, self.score
        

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
    def __init__(self, position, angle, object_type, img_path, scale_factor):
        super().__init__(position, angle, "food", img_path, scale_factor)
        self.set_cell(cell_at(position))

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
        self.n_wins = 0 # full boards, after school
        self.last_filled = 0 # part of the board that was filled in the last game, from 0 to 1
        self.agents=[]
        self.go_agent_0 = Agent([368, 208],0,"agent",r"./images/head_32.png",abs(1.331));self.agents.append(self.go_agent_0)
        self.enemies=[]
        self.static_game_objects = [self.agents,self.enemies]
        
        self.reset()
    
    def reset(self):
        self.score = 0
        self.timer = 0
        self.resetTimer = 1_000
        self.walls=[]
        self.foods=[]
        self.go_food_0 = Food([560, 80],0,"food",r"./images/fd_32.png",abs(1.331));self.foods.append(self.go_food_0)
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
        columns, rows = self.agents[0].grid
        taken = [part.cell for agent in self.agents for part in agent.body] + [other.cell for other in self.foods]
        free = [(column,row) for column in range(columns) for row in range(rows) if (column,row) not in taken]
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
        columns, rows = self.agents[0].grid
        pygame.draw.rect(self.display, "#5a5a5a", (0, 0, columns*CELL_SIZE, rows*CELL_SIZE), 1) # the edge of the world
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
            if not agent.isDead and not agent.hasWon:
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
                # add results to memory, and learn from it
                agent.remember(previous_env, new_move, reward, new_env, done)
                agent.train_from_memory()

        # if every snake finished, then the game is over. Show the result and begin again
        if all(agent.isDead or agent.hasWon for agent in self.agents):
            self.finish_game()
            self.reset()

    # FD. finish_game()
    # Signature: None -> None
    # purp. count the result of a game, and show it in the title of the window
    def finish_game(self):
        self.n_games += 1
        for agent in self.agents:
            agent.n_games += 1
            self.last_filled = len(agent.body)/agent.n_cells()
            if agent.hasWon and agent.grid == GRID:
                self.n_wins += 1
                self.draw()
                pygame.time.wait(WIN_PAUSE)
            place = "school" if agent.in_school() else "full board"
            pygame.display.set_caption(f"Snake | {place} | game {self.n_games} | last game filled {self.last_filled:.0%} | wins {self.n_wins}")


gameManager = GameManager()
############### CODE ###################

while True:
    gameManager.draw()
    gameManager.update()
    gameManager.clock.tick(FPS)
    

        