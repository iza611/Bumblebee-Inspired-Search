#! usr/bin/env python

import rospy
from os import environ
from deap import base, creator, tools, algorithms
import string
from random import randint, random, choice
from std_msgs.msg import Int8MultiArray
from cr_week12_test.srv import foraging_sim, foraging_simRequest
from tqdm import tqdm

environ['ROSCONSOLE_FORMAT'] = '[${time:%H:%M:%S}] ${message}'

creator.create("FitnessMax", base.Fitness, weights=(1.0, ))
creator.create("Individual", list, fitness=creator.FitnessMax)

toolbox = base.Toolbox()

def generate_gene():
    return randint(0,1)
toolbox.register("attr_char", generate_gene)

toolbox.register("individual", tools.initRepeat, creator.Individual, toolbox.attr_char, n=10)
toolbox.register("population", tools.initRepeat, list, toolbox.individual)

def mutate_phrase(individual,indpb=0.05):
    for i in range(10):
        if random() < indpb:
            individual[0] = toolbox.attr_char()
toolbox.register("mutate", mutate_phrase, indpb=0.05)
toolbox.register("select", tools.selBest, k=5)
toolbox.register("mate", tools.cxTwoPoint)

pop_size = 30
pop = toolbox.population(n=pop_size)
print(f"Generated population of size {len(pop)}.")
average_social = sum(sum(ind) for ind in pop) / (len(pop)*len(pop[0]))
print(f"AVERAGE PERSONALITY: S{average_social:.2f}")

def main(data):
    global pop
    max_ngen = 100

    # rospy.loginfo(f"pop {type(pop)}:\n{pop}")
    pop_flattened = [item for sublist in pop for item in sublist]
    # rospy.loginfo(f"pop {type(pop_flattened)}:\n{pop_flattened}\n[{len(pop_flattened)},]")
    # rospy.loginfo(f"flowers:\n{type(data.data)}\n{data.data}")

    rospy.wait_for_service('foraging_simulation')
    try:
        service1_proxy = rospy.ServiceProxy('foraging_simulation', foraging_sim)
        resp = service1_proxy(foraging_simRequest(pop = pop_flattened, flowers = data.data))
        # rospy.loginfo(f"{rospy.get_caller_id()} Received fitness.")
    except rospy.ServiceException as e:
        rospy.logerr("Service call failed: {}".format(e))

    CXPB, MUTPB = 0.5, 0.2

    fitness = [(x,) for x in resp.fitness]
    # rospy.loginfo("RECEIVED FITNESS.")
    # rospy.loginfo(f"TEST\nRECEIVED FITNESS:\n{fitness}")
    for ind, fit in zip(pop, fitness):
        ind.fitness.values = fit

    # fits = []
    # for ind in pop:
    #     fits.append(ind.fitness.values[0])
    fits = [ind.fitness.values[0] for ind in pop]
    # rospy.loginfo(fits)

    print("Run genetic algorithm for max. 100 generations (stop if at least one bee has fitness = 1.0):")
    g = 0
    for g in tqdm(range(max_ngen)):
        g += 1
        if max(fits) == 1.0:
            # print(f"Finished after {g} generations. At least one bee has fitness = 1.0.")
            average_social = sum(sum(ind) for ind in pop) / (len(pop)*len(pop[0])) * 100
            # print(f"AVERAGE PERSONALITY: S{average_social:.2f}")
            break
        
        offspring = toolbox.select(pop)
        offspring = [toolbox.clone(ind) for ind in offspring]
        while len(offspring) < pop_size:
            offspring.append(toolbox.clone(choice(offspring)))
        # offspring = list(map(toolbox.clone, offspring))
                         
        for child1, child2 in zip(offspring[::2], offspring[1::2]):
            if random() < CXPB:
                toolbox.mate(child1, child2)
                del child1.fitness.values
                del child2.fitness.values

        for mutant in offspring:
            if random() < MUTPB:
                toolbox.mutate(mutant)
                del mutant.fitness.values

        # invalid_ind = [ind for ind in offspring if not ind.fitness.valid]
        # invalid_ind_flattened = [item for sublist in invalid_ind for item in sublist]

        offspring_flattened = [item for sublist in offspring for item in sublist]

        rospy.wait_for_service('foraging_simulation')
        try:
            service1_proxy = rospy.ServiceProxy('foraging_simulation', foraging_sim)
            resp = service1_proxy(foraging_simRequest(pop = offspring_flattened, flowers = data.data))
            # rospy.loginfo(f"{rospy.get_caller_id()} Received fitness.")
        except rospy.ServiceException as e:
            rospy.logerr("Service call failed: {}".format(e))
        fitness = [(x,) for x in resp.fitness]
        # rospy.loginfo(f"RECEIVED FITNESS")

        for ind, fit in zip(offspring, fitness):
            ind.fitness.values = fit

        pop[:] = offspring

        fits = [ind.fitness.values[0] for ind in pop]

    average_social = sum(sum(ind) for ind in pop) / (len(pop)*len(pop[0]))
    print(f"AVERAGE PERSONALITY: S{average_social:.2f}")
    return 

def genetic_algorithm():
    rospy.init_node("genetic_algorithm")
    rospy.Subscriber('flowers', Int8MultiArray, main)
    rospy.spin()

if __name__ == '__main__':
    genetic_algorithm()
