#!/usr/bin/env python3
"""
Demo launch file for URDF.FINAL with MoveIt and mock hardware
Save as: urdf_final_moveit_config/launch/demo.launch.py
"""

from launch import LaunchDescription
from launch.actions import OpaqueFunction
from launch_ros.actions import Node
import os
from ament_index_python.packages import get_package_share_directory
import yaml


def load_yaml(package_name, file_path):
    """Load a yaml file from package"""
    package_path = get_package_share_directory(package_name)
    absolute_file_path = os.path.join(package_path, file_path)
    
    try:
        with open(absolute_file_path, 'r') as file:
            return yaml.safe_load(file)
    except EnvironmentError:
        return None


def launch_setup(context, *args, **kwargs):
    
    # Get package directory
    moveit_config_pkg = get_package_share_directory("urdf_final_moveit_config")
    
    # Load robot description
    robot_description_file = os.path.join(moveit_config_pkg, "urdf", "urdf_final.urdf.xacro")
    
    # Process xacro to get URDF
    from xacro import process_file
    robot_description_config = process_file(robot_description_file)
    robot_description_text = robot_description_config.toxml()
    
    # CRITICAL: Replace Gazebo hardware with mock hardware if present
    robot_description_text = robot_description_text.replace(
        'gz_ros2_control/GazeboSimSystem',
        'mock_components/GenericSystem'
    )
    robot_description_text = robot_description_text.replace(
        'gazebo_ros2_control/GazeboSystem',
        'mock_components/GenericSystem'
    )
    
    robot_description = {"robot_description": robot_description_text}
    
    # Load SRDF
    srdf_file = os.path.join(moveit_config_pkg, "config", "urdf_final.srdf")
    with open(srdf_file, 'r') as file:
        robot_description_semantic = {"robot_description_semantic": file.read()}
    
    # Load kinematics
    kinematics_yaml = load_yaml("urdf_final_moveit_config", "config/kinematics.yaml")
    robot_description_kinematics = {"robot_description_kinematics": kinematics_yaml}
    
    # Load OMPL planning pipeline config
    ompl_planning_yaml = load_yaml("urdf_final_moveit_config", "config/ompl_planning.yaml")
    
    # Create the planning pipeline parameters dict (like working example)
    planning_pipelines = {
        "planning_pipelines": ["ompl"],
        "ompl": ompl_planning_yaml,
    }
    
    # Load controllers config
    controllers_yaml = load_yaml("urdf_final_moveit_config", "config/moveit_controllers.yaml")
    moveit_controllers = {
        "moveit_simple_controller_manager": controllers_yaml.get("moveit_simple_controller_manager", {}),
        "moveit_controller_manager": controllers_yaml.get("moveit_controller_manager", 
            "moveit_simple_controller_manager/MoveItSimpleControllerManager"),
    }
    
    # Trajectory execution parameters
    trajectory_execution = {
        "moveit_manage_controllers": True,
        "trajectory_execution.allowed_execution_duration_scaling": 1.5,
        "trajectory_execution.allowed_goal_duration_margin": 0.5,
        "trajectory_execution.allowed_start_tolerance": 0.05,  # Increased from 0.01
        "trajectory_execution.execution_duration_monitoring": False,
    }
    
    # Planning scene monitor parameters
    planning_scene_monitor_parameters = {
        "publish_planning_scene": True,
        "publish_geometry_updates": True,
        "publish_state_updates": True,
        "publish_transforms_updates": True,
        "publish_robot_description": True,
        "publish_robot_description_semantic": True,
    }
    
    # Joint limits
    joint_limits_yaml = load_yaml("urdf_final_moveit_config", "config/joint_limits.yaml")
    robot_description_planning = {"robot_description_planning": joint_limits_yaml}
    
    # Combine all move_group parameters
    move_group_params = [
        robot_description,
        robot_description_semantic,
        robot_description_kinematics,
        planning_pipelines,
        trajectory_execution,
        moveit_controllers,
        planning_scene_monitor_parameters,
        robot_description_planning,
    ]
    
    # Static TF for world to base_link
    static_tf_node = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        name="static_transform_publisher",
        output="log",
        arguments=["0", "0", "0", "0", "0", "0", "world", "base_link"],
    )
    
    # Robot State Publisher
    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[robot_description],
    )
    
    # ROS 2 Control Node with MOCK hardware
    ros2_controllers_path = os.path.join(moveit_config_pkg, "config", "ros2_controllers.yaml")
    
    ros2_control_node = Node(
        package="controller_manager",
        executable="ros2_control_node",
        parameters=[robot_description, ros2_controllers_path],
        output="screen",
    )
    
    # Joint State Broadcaster Spawner
    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster", "-c", "/controller_manager"],
        output="screen",
    )
    
    # Arm Controller Spawner
    arm_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["arm_controller", "-c", "/controller_manager"],
        output="screen",
    )
    
    # Move Group Node
    move_group_node = Node(
        package="moveit_ros_move_group",
        executable="move_group",
        output="screen",
        parameters=move_group_params,
    )
    
    # RViz Node
    rviz_config_file = os.path.join(moveit_config_pkg, "config", "moveit.rviz")
    
    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        arguments=["-d", rviz_config_file],
        parameters=move_group_params,
    )
    
    return [
        static_tf_node,
        robot_state_publisher,
        ros2_control_node,
        joint_state_broadcaster_spawner,
        arm_controller_spawner,
        move_group_node,
        rviz_node,
    ]


def generate_launch_description():
    return LaunchDescription([
        OpaqueFunction(function=launch_setup)
    ])
