#! usr/bin/env python

import rospy
from os import environ
from std_msgs.msg import Int8MultiArray
from random import sample
from numpy import array

environ['ROSCONSOLE_FORMAT'] = '[${time:%H:%M:%S}] ${message}'

def generator(var_lvl):
    rospy.init_node('world_generator')
    pub = rospy.Publisher('flowers', Int8MultiArray, queue_size=10)
    
    foraging_time = 20 # seconds 
    rate = rospy.Rate(1/(foraging_time))

    while not rospy.is_shutdown():

        a, b = 5, 5   # 6x6
        no_flowers = (a+1)*(b+1)   

        if(var_lvl=="0"):
            n = equally_divided_nectar = round(100/no_flowers)
            flowers_nectar = Int8MultiArray(data = [n for _ in range(no_flowers)])
            pub.publish(flowers_nectar)
            rospy.loginfo(f"Generated {no_flowers} flowers with nectar distribution:\n{array(flowers_nectar.data).reshape(a+1, b+1)}")

        else:
            selected_flowers_id = sample(range(no_flowers), 2)
            # selected_flowers_id = [randint(0, 11), randint(0, 11)]
            rospy.loginfo(f"Selected two flowers: {selected_flowers_id}.")
            flowers_nectar = [0 for _ in range(no_flowers)]
            flowers_nectar[selected_flowers_id[0]] = 50
            flowers_nectar[selected_flowers_id[1]]= 50
            flowers_nectar = Int8MultiArray(data = flowers_nectar)

            pub.publish(flowers_nectar)
            rospy.loginfo(f"Generated {no_flowers} flowers with nectar distribution:\n{array(flowers_nectar.data).reshape(a+1, b+1)}")

        rate.sleep()

if __name__ == '__main__':
    try:
        variance_level = input("Enter 0 for no-variance world and 1 for high-variance world:")
        generator(variance_level)
    except rospy.ROSInterruptException:
        pass