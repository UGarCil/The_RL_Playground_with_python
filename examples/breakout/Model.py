import copy
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import os

TARGET_UPDATE = 500 # training steps between two updates of the target network

class Linear_QNet(nn.Module):
    def __init__(self, input_size, hidden_size, output_size):
        super().__init__()
        self.block1 = nn.Sequential(nn.Linear(input_size,hidden_size),
                                    nn.ReLU(),
                                    nn.Linear(hidden_size,hidden_size//2),
                                    nn.ReLU(),
                                    nn.Linear(hidden_size//2,hidden_size//3),
                                    nn.ReLU(),
                                    nn.Linear(hidden_size//3,output_size),
                                    )
        # self.linear1 = nn.Linear(input_size, hidden_size)
        # self.linear2 = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        # x = F.relu(self.linear1(x))
        # x = self.linear2(x)
        x = self.block1(x)
        # x = F.softmax(x)
        # print(x.shape)
        return x

    def save(self, file_name='model.pth'):
        model_folder_path = './model'
        if not os.path.exists(model_folder_path):
            os.makedirs(model_folder_path)

        file_name = os.path.join(model_folder_path, file_name)
        torch.save(self.state_dict(), file_name)

    # bring back a model saved before, e.g. self.model.load("agent_0.pth") in the Agent's __init__
    def load(self, file_name='model.pth'):
        self.load_state_dict(torch.load(os.path.join('./model', file_name)))


# This trainer is different from the one that rlpp exports. It is a "Double DQN with a target network":
# - The goal of the training is calculated with a second network, the target, that changes only once in a while.
#   With only one network, the goal would move every time the network learns
# - The model chooses the best next move, and the target says how good it is. This avoids being too optimistic
class QTrainer:
    def __init__(self, model, lr, gamma):
        self.gamma = gamma
        self.model = model
        self.target = copy.deepcopy(model)
        self.optimizer = optim.Adam(model.parameters(), lr=lr)
        self.criterion = nn.SmoothL1Loss() # like MSELoss, but calmer with big errors
        self.n_steps = 0

    # how much the model changes in each training step
    def set_learning_rate(self, lr):
        for group in self.optimizer.param_groups:
            group['lr'] = lr

    # Learn from many experiences at the same time. Each argument is a list with one item per experience
    def train_step(self, states, actions, rewards, next_states, dones):
        states = torch.tensor(np.array(states), dtype=torch.float)
        next_states = torch.tensor(np.array(next_states), dtype=torch.float)
        chosen = torch.tensor(actions).argmax(dim=1, keepdim=True) # index of the action taken
        rewards = torch.tensor(rewards, dtype=torch.float)
        dones = torch.tensor(dones, dtype=torch.float)

        # Q_new = reward + gamma * value of the best next move, or only the reward if the game ended
        with torch.no_grad():
            best_next = self.model(next_states).argmax(dim=1, keepdim=True)
            next_value = self.target(next_states).gather(1, best_next).squeeze(1)
            Q_new = rewards + self.gamma * next_value * (1 - dones)

        pred = self.model(states).gather(1, chosen).squeeze(1)
        self.optimizer.zero_grad()
        self.criterion(pred, Q_new).backward()
        self.optimizer.step()

        self.n_steps += 1
        if self.n_steps % TARGET_UPDATE == 0:
            self.target.load_state_dict(self.model.state_dict())
