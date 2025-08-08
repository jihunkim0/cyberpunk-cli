#!/usr/bin/env python3

from cyberpunk_cli.character.character import Character
from cyberpunk_cli.character.lifepath import LifepathType
from cyberpunk_cli.combat import CombatEngine, CombatAction, ActionType
from cyberpunk_cli.combat.combat_engine import CombatParticipant
from cyberpunk_cli.combat.enemy import ENEMY_CATALOG

def create_sample_character():
    char = Character(name="V", lifepath_type=LifepathType.STREET_KID)
    
    char.stats.attributes["reflexes"].value = 8
    char.stats.attributes["body"].value = 7
    char.stats.attributes["cool"].value = 6
    char.stats.skills["handguns"].level = 5
    
    return char

def run_combat_example():
    print("=== Cyberpunk 2077 Combat System Demo ===\n")
    
    combat = CombatEngine()
    
    player = create_sample_character()
    player_participant = CombatParticipant.from_character(player, "liberty")
    
    enemy_template = ENEMY_CATALOG["scavenger_grunt"]
    enemy_participant = enemy_template.create_participant("enemy_scav1")
    
    combat.add_participant(player_participant)
    combat.add_participant(enemy_participant)
    
    print("Combat participants:")
    print(f"- {player_participant.name} (Health: {player_participant.health_current}/{player_participant.health_max})")
    print(f"- {enemy_participant.name} (Health: {enemy_participant.health_current}/{enemy_participant.health_max})")
    print()
    
    messages = combat.start_combat()
    for msg in messages:
        print(msg)
    print()
    
    turn_count = 0
    max_turns = 10
    
    while combat.combat_active and turn_count < max_turns:
        turn_count += 1
        current = combat.get_current_participant()
        
        if current.participant_id.startswith("player_"):
            print(f"Turn {turn_count}: {current.name}'s turn")
            action = CombatAction(
                action_type=ActionType.ATTACK,
                target_id="enemy_scav1",
                weapon_name="liberty"
            )
        else:
            print(f"Turn {turn_count}: {current.name}'s turn (AI)")
            enemy_template = ENEMY_CATALOG["scavenger_grunt"]
            action = enemy_template.get_ai_action(current, combat.participants)
        
        messages = combat.process_action(action)
        for msg in messages:
            print(f"  {msg}")
        
        if not combat.combat_active:
            print("\nCombat ended!")
            break
            
        print()
    
    if combat.combat_active:
        print("\nMax turns reached, combat continues...")
    
    print("\nFinal combat state:")
    state = combat.get_combat_state()
    for pid, info in state["participants"].items():
        print(f"- {info['name']}: {info['health']} HP, Status: {info['state']}")

if __name__ == "__main__":
    run_combat_example()