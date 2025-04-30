#! usr/bin/env python

import rospy
from random import choices, randint
from math import sqrt

# [nectar amount, [bee on the flowers ids], cumulative time, nectar available to share]
flowers = {(0,0): [0, [], 0, 0], 
           (0,1): [0, [], 0, 0],
           (0,2): [0, [], 0, 0],
           (0,3): [0, [], 0, 0],
           (1,0): [0, [], 0, 0],
           (1,1): [0, [], 0, 0],
           (1,2): [0, [], 0, 0],
           (1,3): [0, [], 0, 0],
           (2,0): [0, [], 0, 0],
           (2,1): [0, [], 0, 0],
           (2,2): [0, [], 0, 0],
           (2,3): [0, [], 0, 0]} 

def social_select(bee):
    select_flower = (-1, 0)

    # only check unvisited positions
    left = {}
    for flower, data in flowers.items():
        if flower in bee.past_pos or flower==bee.current_pos:
            continue
        left[flower] = data

    # select max cumulative time
    select_flower = max(left, key=lambda x: left[x][2])
    print(f"S{bee.id}-{select_flower}")
    return select_flower

# TODO 
# CHANGE TO LOOK FOR MOST ALIENATED AREAS AND GO THERE
# random select
def individual_select(bee):
    select_flower = (-1, 0)
    # score = 100
    # for flower, data in flowers.items():
    #     # only unvisited
    #     if flower in bee.past_pos:
    #         continue

    #     distance = sqrt((flower[0]-bee.current_pos[0])**2 + (flower[1]-bee.current_pos[1])**2)
    #     no_bees = len(data[1])
    #     # penalty for flowers in busy areas
    #     penalty = 0
    #     neighbours = [(flower[0]-1, flower[1]), (flower[0], flower[1]-1), (flower[0]-1, flower[1]-1),
    #                   (flower[0]+1, flower[1]), (flower[0], flower[1]+1), (flower[0]+1, flower[1]+1),
    #                   (flower[0]-1, flower[1]+1), (flower[0]+1, flower[1]-1)]
    #     for neighbor in neighbours:
    #         if neighbor in flowers:
    #             neighbor_bees = len(flowers[neighbor][1])
    #             if neighbor_bees > 5:
    #                 penalty += 1

    #     # score each flower
    #     total_score = distance + no_bees + penalty

    #     if total_score < score:
    #         select_flower = flower
    #         score = total_score

    select_flower = (randint(0,2), randint(0,3))
    while select_flower in bee.past_pos or select_flower==bee.current_pos:
        select_flower = (randint(0,2)), (randint(0,3))

    print(f"I{bee.id}-{select_flower}")
    
    return select_flower

class Bee():
    def __init__(self, genes, i):
        self.genes = genes
        self.social_choice_prob = sum(self.genes) / len(self.genes)
        self.individual_choice_prop = 1 - self.social_choice_prob
        self.id = i
        self.nectar = 0
        self.max_nectar = 5
        self.current_pos = (-1, 0)
        self.time_current_pos = 0
        self.past_pos = []
        self.plan = "STAY"          # "STAY" / "MOVE" / "STOP"
        self.next_pos = (-1, 0)
        self.step_count = 0

    def decide_next_step(self):
        # stop when collected 5ml or visited all positions
        if self.nectar >= self.max_nectar: self.plan = "STOP"
        elif all(f in self.past_pos for f in list(flowers.keys())): self.plan = "STOP"


        elif self.current_pos in flowers:        # to make sure not checking at (-1,0) position
            if flowers[self.current_pos][0]>0.1: self.plan = "STAY"       # stay if there is honey at current pos
            else: self.plan = "MOVE"            # otherwise move

        else: self.plan = "MOVE"        # if at (-1,0) then move

        return f"Bee {self.id} decision: {self.plan}"
    
    def plan_next_step(self):
        if self.plan == "STOP": self.next_pos = (-1,0)    
        if self.plan == "STAY": self.next_pos = self.current_pos      
        if self.plan == "MOVE":
            # select flowers socially and individually most appealling
            socially_appealing_flower = social_select(self)
            individually_appealing_flower = individual_select(self)

            # randomly pick goal, weighted by genes
            goal_pos = choices([socially_appealing_flower, individually_appealing_flower], 
                                    weights = [self.social_choice_prob, self.individual_choice_prop])[0]
            
            # step in the goal direction
            diff = (goal_pos[0] - self.current_pos[0], goal_pos[1] - self.current_pos[1])
            self.next_pos = (self.current_pos[0] + (1 if diff[0] > 0 else -1 if diff[0] < 0 else 0),
                        self.current_pos[1] + (1 if diff[1] > 0 else -1 if diff[1] < 0 else 0))
            
        return f"Bee {self.id} plan: {self.next_pos}"
    
    def step(self, step_count):
        if self.plan == "STOP":
            if self.step_count == 0:           # this will happen only once, when "STOP" is first time called
                self.step_count = step_count
                flowers[self.current_pos][1].remove(self.id)
                flowers[self.current_pos][2] -= self.time_current_pos
                self.past_pos.append(self.current_pos)

            self.current_pos = (-1, 0)
            self.time_current_pos = 0
        
        if self.plan == "STAY":
            self.time_current_pos += 1
            flowers[self.current_pos][2] += 1        # increase cumulative time

        if self.plan == "MOVE":
            if self.current_pos in flowers:        # check if not at (-1,0)
                flowers[self.current_pos][1].remove(self.id)
                flowers[self.current_pos][2] -= self.time_current_pos
            self.past_pos.append(self.current_pos)

            self.current_pos = self.next_pos
            self.time_current_pos = 0
            flowers[self.current_pos][1].append(self.id)
    
    def collect(self):
        if self.time_current_pos > 0:       # only the ones that came in previous round and decided to "STAY", not the ones that just came now
            nectar_available = flowers[self.current_pos][3]     # calculated in callback between step and collect

            space_left = 5 - self.nectar
            if nectar_available >= space_left: collect = space_left
            else: collect = nectar_available

            self.nectar += collect
            flowers[self.current_pos][0] -= collect

def callback(data):
    collected_nectar = {i: [(0,0) for _ in range(5)] for i in range(57)}  # this will be filled with values after each bout and used to calculate fitness

    for bout in range(5):

        # instatiate bees at the start
        bees = []
        for i in range(57):
            genes = data.pop[i*10 : (i+1)*10]
            bee = Bee(genes, i)
            bees.append(bee)

        # and flowers
        for i, key in enumerate(sorted(flowers.keys())):
            flowers[key] = [data.flowers[i], [], 0, 0]
        
        step_count = 0
        while sum(flowers[f][0] for f in flowers) > 0.2 or step_count > 1000:
            # each bee is planning
            for bee in bees:
                bee.decide_next_step()
                bee.plan_next_step()
            
            # divide nectar based on who was already there
            for k, v in flowers.items():
                if v[0] > 0 and v[0] < len(v[1]): v[3] = v[0]/len(v[1])
                elif v[0] >= len(v[1]) and len(v[1])>0: v[3] = 1
                else: pass

            # step and collect
            for bee in bees:
                bee.step(step_count)
                bee.collect()
            step_count += 1

        # save performance from this bout in collected_nectar
        for bee in bees:
            if bee.step_count == 0: bee.step_count = step_count
            score = (bee.nectar, bee.step_count)
            collected_nectar[bee.id][bout] = score

    fitness = []
    for bee, score in collected_nectar.items():
        # TODO
        # this might be wrong because i think it is imPOSSIBLE to collect 5ml in 1 step lol
        # only 1ml per step
        # plus, the first one is (-1,0)...
        # so maybe max is 5/6
        # nectar_per_step = sum(d[0] for d in score) / sum(d[1] for d in score) # max 5/1 = 5 ; min 0/10000 = 0
        total_nectar = sum(d[0] for d in score) # max 25 ; min 0

        fit = (total_nectar) / 25

        fitness.append(fit)

    return fitness

# TODO
# finish connecting with ROS
def simulator():
    rospy.init_node("simulator")

# for testing
class MockData():
    def __init__(self, flowers, bees):
        self.pop = bees
        self.flowers = flowers
from random import randint

if __name__ == '__main__':
    # simulator()

    # test
    pop = [randint(0,1) for _ in range(57*10)]
    # data = MockData([0,0,0,0,0,0,50,0,0,50,0,0], pop)
    data = MockData([8,8,8,8,8,8,8,8,8,8,8,8], pop)
    print(data.pop)
    print(data.flowers)
    callback(data)