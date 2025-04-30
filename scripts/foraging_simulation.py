#! usr/bin/env python

import rospy
from random import choices, randint
from tqdm import tqdm
from cr_week12_test.srv import foraging_sim, foraging_simResponse
from os import environ

environ['ROSCONSOLE_FORMAT'] = '[${time: %H:%M:%S}] ${message}'

# [nectar amount, [bee on the flowers ids], cumulative time, nectar available to share]
# flowers = {(0,0): [0, [], 0, 0], 
#            (0,1): [0, [], 0, 0],
#            (0,2): [0, [], 0, 0],
#            (0,3): [0, [], 0, 0],
#            (1,0): [0, [], 0, 0],
#            (1,1): [0, [], 0, 0],
#            (1,2): [0, [], 0, 0],
#            (1,3): [0, [], 0, 0],
#            (2,0): [0, [], 0, 0],
#            (2,1): [0, [], 0, 0],
#            (2,2): [0, [], 0, 0],
#            (2,3): [0, [], 0, 0]} 

a, b = 5, 5  # define flower field dimensions
flowers = {}
for i in range(a+1):
    for j in range(b+1):
        flowers[(i,j)] = [0, [], 0, 0]

flowers_visual = {}
f_id = 1
for i in range(a+1):
    for j in range(b+1):
        flowers_visual[(i,j)] = [f"nectar left: {0.0}", f"bees: {0}"]
        f_id += 1

def social_select(bee):
    select_flower = (-1, 0)

    # only check unvisited positions
    left = {}
    for flower, data in flowers.items():
        if flower in bee.past_pos or flower==bee.current_pos:
            continue
        left[flower] = data

    # select max cumulative time
    # if len(left) == 0: select_flower = (randint(0,a)), (randint(0,b))   # rare case when here is 

    select_flower = max(left, key=lambda x: left[x][2])
    if flowers[select_flower][2] == 0: 
        select_flower = max(left, key=lambda x: len(left[x][1]))
    return select_flower

def individual_select(bee):
    select_flower = (-1, 0)

    select_flower = (randint(0,a), randint(0,b))
    while select_flower in bee.past_pos or select_flower==bee.current_pos:
        select_flower = (randint(0,a)), (randint(0,b))
    
    return select_flower

class Bee():
    def __init__(self, i, genes):
        self.id = i
        self.genes = genes
        self.social_choice_prob = sum(self.genes) / len(self.genes)
        self.individual_choice_prop = 1 - self.social_choice_prob
        
        self.nectar = 0
        self.max_nectar = 5
        self.current_pos = (-1, 0)
        self.time_current_pos = 0
        self.past_pos = []
        self.plan = "STAY" # "STAY" / "MOVE" / "STOP"
        self.next_pos = (-1, 0)
        self.step_count = 0

    def decide_next_step(self):
        # stop when collected 5ml or visited all positions
        if self.nectar >= self.max_nectar: self.plan = "STOP"
        elif all(f in self.past_pos for f in list(flowers.keys())): self.plan = "STOP"


        elif self.current_pos in flowers:        # to make sure not checking at (-1,0) position
            if flowers[self.current_pos][0]>0.01: self.plan = "STAY"       # stay if there is honey at current pos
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

            # randomly pick goal, weighted by personality
            goal_pos = choices([socially_appealing_flower, individually_appealing_flower], 
                                    weights = [self.social_choice_prob, self.individual_choice_prop])[0]
            
            # plan next position in the goal direction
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
                flowers_visual[self.current_pos][1] = f"bees: {len(flowers[self.current_pos][1])}"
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
                flowers_visual[self.current_pos][1] = f"bees: {len(flowers[self.current_pos][1])}"
            self.past_pos.append(self.current_pos)

            self.current_pos = self.next_pos
            self.time_current_pos = 0
            flowers[self.current_pos][1].append(self.id)
            flowers_visual[self.current_pos][1] = f"bees: {len(flowers[self.current_pos][1])}"
    
    def collect(self):
        if self.time_current_pos > 0:       # only the ones that came in previous round and decided to "STAY", not the ones that just came now
            nectar_available = flowers[self.current_pos][3]     # calculated in callback between step and collect

            space_left = 5 - self.nectar
            if nectar_available >= space_left: collect = space_left
            else: collect = nectar_available

            self.nectar += collect
            flowers[self.current_pos][0] -= collect
            flowers_visual[self.current_pos][0] = f"nectar left: {flowers[self.current_pos][0]}"

def callback(data):
    pop_size = 30
    # pop_size = int(len(data.pop)/10)
    # rospy.loginfo("Received 30 bees and 36 flowers. Staring the foraging simulation.")
    collected_nectar = {i: [(0,0) for _ in range(5)] for i in range(pop_size)}  # this will be filled with values after each bout and used to calculate fitness

    for bout in range(5):
        # tqdm.write(f"Starting bout {bout}/5.")

        # instatiate bees at the start
        bees = []
        for i in range(pop_size):
            genes = data.pop[i*10 : (i+1)*10]
            bee = Bee(i, genes)
            bees.append(bee)

        # and flowers
        for i, key in enumerate(sorted(flowers.keys())):
            flowers[key] = [data.flowers[i], [], 0, 0]
            flowers_visual[key] = [f"nectar left: {data.flowers[i]}", f"bees: {0}"]
        
        step_count = 0
        nectar_remaining = sum(flowers[f][0] for f in flowers)
        while nectar_remaining > 0.3 and step_count < 1000:
            
            # decide to STOP, STAY or MOVE and plan next position 
            for bee in bees:
                bee.decide_next_step()
                bee.plan_next_step()
            
            # divide nectar between the bees
            for k, v in flowers.items():
                if v[0] > 0 and v[0] < len(v[1]): v[3] = v[0]/len(v[1])
                elif v[0] >= len(v[1]) and len(v[1])>0: v[3] = 1
                else: pass

            # move the the planned position and collect nectar
            for bee in bees:
                bee.step(step_count)
                bee.collect()

            # update
            nectar_remaining = sum(flowers[f][0] for f in flowers)
            step_count += 1
            # tqdm.write(f"Nectar remaining: {nectar_remaining:.2f}.")
            # tqdm.write(f"Step {step_count}/1000.")

        # tqdm.write(f"Bout {bout} completed.")

        # save performance from this bout in collected_nectar
        for bee in bees:
            if bee.step_count == 0: bee.step_count = step_count
            score = (bee.nectar, bee.step_count)
            collected_nectar[bee.id][bout] = score

    final_fitness = []
    for bee, score in collected_nectar.items():
        total_nectar = sum(d[0] for d in score) # max 25 ; min 0
        fit = (total_nectar) / 25
        final_fitness.append(fit)

    # rospy.loginfo("\nFitness:")
    for i in range(pop_size):
        tqdm.write(f"Bee {i} (S{bees[i].social_choice_prob}) scored {final_fitness[i]}.")
    return foraging_simResponse(fitness = final_fitness)

def simulator():
    rospy.init_node("simulator")
    rospy.Service('foraging_simulation', foraging_sim, callback)
    rospy.loginfo('Service ready.')
    rospy.spin()

# class MockData():
#     def __init__(self, flowers, bees):
#         self.pop = bees
#         self.flowers = flowers

if __name__ == '__main__':
    simulator()

    # p = [randint(0,1) for _ in range(30*10)]
    # f = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 50, 0, 0, 0, 0, 0, 50, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    # # f = [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3]
    # data = MockData(f, p)
    # print(data.pop)
    # print(data.flowers)
    # callback(data)
