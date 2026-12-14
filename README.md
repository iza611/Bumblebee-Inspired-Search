Some of the slides from the [Copy When Uncertain Presentation.pdf](Copy When Uncertain Presentation.pdf) of this project:

![Logo](readme_imgs/Fig1.png) 
![Icon](readme_imgs/Fig2.png)
![Logo](readme_imgs/Fig3.png) 
![Icon](readme_imgs/Fig4.png)
![Icon](readme_imgs/Fig5.png)

Steps to run the package:
1) Dwonload the project and copy the content into new folder cr_week12_test 
2) Place the cr_week12_test folder inside directory ~/your_ws/src 
(replace 'your_ws' with the name of the desired workspace)
3) Open a terminal and run command:  cd ~/your_ws/  
4) Run command:  catkin_make
5) Run command:  roscore
6) Open three new terminal windows 
7) In the first newly opened window run command: rosrun cr_week12_test foraging_simulation.py
8) In the second newly opened window run command: rosrun cr_week12_test world_generator.py
9) In the third newly opened window run command: rosrun cr_week12_test genetic_algorithm.py
