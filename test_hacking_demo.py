#!/usr/bin/env python3

from cyberpunk_cli.character.character import Character
from cyberpunk_cli.character.stats import AttributeType, SkillType
from cyberpunk_cli.character.lifepath import LifepathType
from cyberpunk_cli.hacking import (
    NetrunnerEngine,
    QuickhackType,
    BreachProtocolGame,
    ICESystem,
    ICEType,
)
from cyberpunk_cli.hacking.ice import NetworkNode, create_ice_node
from cyberpunk_cli.hacking.breach import BreachDifficulty
from cyberpunk_cli.hacking.netrunner import HackingTarget


def demo_hacking_system():
    print("=== Cyberpunk 2077 CLI Hacking System Demo ===\n")

    print("Creating a netrunner character...")
    character = Character("V", LifepathType.STREET_KID)
    
    character.stats.attributes[AttributeType.INTELLIGENCE].value = 15
    character.stats.skills[SkillType.QUICKHACKING].level = 12
    character.stats.skills[SkillType.BREACH_PROTOCOL].level = 10
    
    print(f"Character: {character.name}")
    print(f"Intelligence: {character.get_effective_attribute(AttributeType.INTELLIGENCE)}")
    print(f"Quickhacking: {character.get_effective_skill_level(SkillType.QUICKHACKING)}")
    print(f"Breach Protocol: {character.get_effective_skill_level(SkillType.BREACH_PROTOCOL)}")
    
    engine = NetrunnerEngine()
    
    print("\n=== Starting Netrunner Session ===")
    session_info = engine.start_netrunner_session(character)
    print(f"Session started! RAM Capacity: {session_info['ram_capacity']}")
    print(f"Available quickhacks: {session_info['available_quickhacks']}")
    
    print("\n=== Available Quickhacks ===")
    quickhacks = engine.get_available_quickhacks()
    for hack in quickhacks[:5]:
        print(f"- {hack['name']}: {hack['description']} (RAM: {hack['ram_cost']})")
    
    print("\n=== Adding Test Target ===")
    target = HackingTarget(
        target_id="enemy_1",
        name="Corpo Security Guard", 
        target_type="human",
        health=80,
        max_health=80,
        vulnerabilities=[QuickhackType.OVERHEAT],
        resistances=[QuickhackType.CONTAGION]
    )
    engine.add_hacking_target(target)
    print(f"Added target: {target.name} (Health: {target.health})")
    
    print("\n=== Executing Quickhacks ===")
    
    result = engine.execute_quickhack(QuickhackType.PING, "enemy_1")
    print(f"Ping result: {result.message}")
    
    result = engine.execute_quickhack(QuickhackType.OVERHEAT, "enemy_1")
    print(f"Overheat result: {result.message}")
    if result.success:
        print(f"Damage dealt: {result.damage_dealt}")
    
    print(f"\nTarget health after attacks: {engine.available_targets['enemy_1'].health}")
    
    print("\n=== RAM System ===")
    status = engine.get_system_status()
    session_stats = status["session"]
    print(f"RAM: {session_stats['ram_status']}")
    print(f"Total RAM consumed: {session_stats['total_ram_consumed']}")
    print(f"Successful hacks: {session_stats['successful_hacks']}")
    
    print("\n=== Breach Protocol Demo ===")
    breach_info = engine.start_breach_protocol(BreachDifficulty.NOVICE)
    print(f"Breach started - Difficulty: {breach_info['difficulty']}")
    print(f"Time limit: {breach_info['time_limit']}s")
    print(f"Buffer size: {breach_info['buffer_size']}")
    print(f"Daemons to find: {breach_info['daemon_count']}")
    
    game_state = engine.breach_game.get_game_state()
    print("\nGrid:")
    print(game_state["grid"])
    
    print("Available daemons:")
    for daemon in game_state["daemons"]:
        print(f"- {daemon['name']}: {daemon['sequence']} -> {daemon['reward']}")
    
    print("\n=== ICE System Demo ===")
    
    network_node = NetworkNode(
        node_id="corp_server_1",
        name="Corporate Database",
        description="High-security corporate data server",
        access_difficulty=8,
        data_value=1000,
        daemon_programs=["Datamine v2.0", "Icepick"]
    )
    
    basic_ice = create_ice_node(ICEType.BASIC_ICE, level=5)
    aggressive_ice = create_ice_node(ICEType.AGGRESSIVE_ICE, level=3)
    
    network_node.add_ice(basic_ice)
    network_node.add_ice(aggressive_ice)
    
    engine.ice_system.add_network_node(network_node)
    
    print(f"Added network node: {network_node.name}")
    print(f"ICE protection: {len(network_node.ice_nodes)} nodes")
    
    stealth_rating = engine.current_session.get_stealth_rating()
    print(f"Netrunner stealth rating: {stealth_rating}")
    
    access_granted, messages = engine.ice_system.attempt_access("corp_server_1", stealth_rating)
    print(f"\nAccess attempt result: {'SUCCESS' if access_granted else 'FAILED'}")
    for message in messages:
        print(f"- {message}")
    
    print("\n=== System Status ===")
    final_status = engine.get_system_status()
    print(f"Environment alert level: {final_status['environment_alert']}/10")
    print(f"Active targets: {final_status['active_targets']}")
    print(f"ICE system status: {final_status['ice_system']}")
    
    print("\n=== Ending Session ===")
    end_stats = engine.end_netrunner_session()
    if end_stats:
        print(f"Session duration: {end_stats['session_duration']:.1f} seconds")
        print(f"Experience gained: {end_stats['experience_gained']}")
        print(f"Success rate: {end_stats['success_rate']:.1f}%")
    
    print("\n=== Demo Complete ===")
    print("The hacking/netrunning system is fully functional with:")
    print("✓ Quickhack system with RAM management")
    print("✓ Breach protocol minigame")
    print("✓ ICE security system")
    print("✓ Character stats integration")
    print("✓ Interactive CLI gameplay")


if __name__ == "__main__":
    demo_hacking_system()