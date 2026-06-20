from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction, SetEnvironmentVariable
from launch_ros.actions import Node
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg_path = get_package_share_directory('helper')
    urdf_file = os.path.join(pkg_path, 'urdf', 'robot.urdf')
    
    with open(urdf_file, 'r') as f:
        robot_desc = f.read()

    return LaunchDescription([

        #.2 Start Gazebo with the selected world
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource([
                get_package_share_directory('gazebo_ros'),
                '/launch/gazebo.launch.py'
            ]),
	    launch_arguments={
		'world': os.path.join(pkg_path, 'worlds', 'hospital.world')
	    }.items()        
        ),

        Node(
            package='gazebo_ros',
            executable='spawn_entity.py',
            arguments=[
                '-file', os.path.join(pkg_path, 'worlds', 'hospital.sdf'),
                '-entity', 'environment_hospital',
                '-x', '0', '-y', '0', '-z', '3.8'
            ],
            output='screen'
        ),

         Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            parameters=[{
                'robot_description': robot_desc,
                'use_sim_time': True,
                'publish_frequency': 100.0
            }],
            output='screen'
        ),

        Node(
            package='gazebo_ros',
            executable='spawn_entity.py',
            arguments=[
                '-topic', '/robot_description',
                '-entity', 'robot',
                '-x', '0.0', '-y', '-13.4', '-z', '4.8'
            ],
            output='screen'
        ),


	TimerAction(
	    period=6.0,
	    actions=[
		Node(
		    package='controller_manager',
		    executable='spawner',
		    arguments=[
		        'joint_state_broadcaster',
		        '--controller-manager', '/controller_manager'
		    ],
		    output='screen'
		)
	    ]
	),

	TimerAction(
	    period=8.0,
	    actions=[
		Node(
		    package='controller_manager',
		    executable='spawner',
		    arguments=[
		        'diff_drive_controller',
		        '--controller-manager', '/controller_manager'
		    ],
		    output='screen'
		)
	    ]
	),

	TimerAction(
	    period=10.0,
	    actions=[
		Node(
		    package='controller_manager',
		    executable='spawner',
		    arguments=[
		        'arm_controller',
		        '--controller-manager', '/controller_manager'
		    ],
		    output='screen'
		)
	    ]
	),

        #Start SLAM later if needed, after base motion is confirmed working
        Node(
            package='slam_toolbox',
            executable='sync_slam_toolbox_node',
            name='slam_toolbox',
            output='screen',
            parameters=[
                os.path.join(pkg_path, 'config', 'slam_toolbox.yaml'),
                {'use_sim_time': True}
            ]
        ),

        # Start arm hold after controllers are fully loaded
#        TimerAction(
#            period=13.0,
#            actions=[
#                ExecuteProcess(
#                    cmd=['python3', arm_hold_script],
#                    output='screen'
#                )
#            ]
#        ),
    ])
