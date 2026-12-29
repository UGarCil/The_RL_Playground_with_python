"""Turning a saved project into a script for the student. See exporter.md."""
import json
import os

from rlpp.object_types import type_of_list

TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), "templates")
INDENT = " " * 8  # the lists are created inside a method of the GameManager

# DD-06. SCRIPT
# script = one of REGULAR, RL, LLM
# interp. the kind of program to write: a plain pygame game, one with agents that learn,
# or one with agents that ask a language model in LM Studio
REGULAR = "regular"
RL = "rl"
LLM = "llm"

# DD. SCRIPT_FILES
# script_files = {SCRIPT: {file name: template name}}
# interp. the files written for each kind of script. The first one is the one to run
SCRIPT_FILES = {
    REGULAR: {"output.py": "regular.txt"},
    RL: {"rl_output.py": "rl_game_manager.txt", "Model.py": "rl_model.txt"},
    LLM: {"llm_output.py": "llm_game_manager.txt", "Brain.py": "llm_brain.txt"},
}


# ---------- atomic algorithms: from CONFIG to lines of code ----------

# FD. object_code
# Signature: OBJECT_TYPE, str, int, dict -> str
def object_code(object_type, list_name, index, saved):
    '''The line that creates one object and adds it to its list'''
    name = f"self.go_{object_type.name}_{index}"
    arguments = (f"{saved['position']},{saved['angle']},\"{saved['object_type']}\","
                 f"r\"{saved['img_path']}\",abs({round(saved['scale_factor'], 4)})")
    return f"{INDENT}{name} = {object_type.class_name}({arguments});self.{list_name}.append({name})\n"


# FD. list_code
# Signature: str, [dict, ...] -> str
def list_code(list_name, saved_objects):
    '''The lines that create one list and all of its objects'''
    code = f"{INDENT}self.{list_name}=[]\n"
    object_type = type_of_list(list_name)
    if object_type is not None:
        for index, saved in enumerate(saved_objects):
            code += object_code(object_type, list_name, index, saved)
    return code


# FD. lists_code
# Signature: CONFIG -> str
def lists_code(config):
    '''The lines that create every list of a CONFIG'''
    return "".join(list_code(list_name, saved_objects) for list_name, saved_objects in config.items())


# FD. names_code
# Signature: CONFIG -> str
def names_code(config):
    '''The names of the lists, separated by commas'''
    return ",".join(f"self.{list_name}" for list_name in config)


# FD. is_kept
# Signature: str -> bool
def is_kept(list_name):
    '''Whether the objects of a list survive the reset of a game'''
    object_type = type_of_list(list_name)
    return object_type is not None and object_type.is_kept


# ---------- atomic algorithms: the files ----------

# FD. read_template
# Signature: str -> str
def read_template(template_name):
    '''The text of a template'''
    with open(os.path.join(TEMPLATES_PATH, template_name), encoding="utf-8") as template:
        return template.read()


# FD. script_paths
# Signature: str, SCRIPT -> [str, ...]
def script_paths(config_path, script):
    '''Where the files of a script go: next to the json file'''
    folder = os.path.dirname(config_path)
    return [os.path.join(folder, file_name) for file_name in SCRIPT_FILES[script]]


# FD. existing_scripts
# Signature: str, SCRIPT -> [str, ...]
def existing_scripts(config_path, script):
    '''The files that an export would replace. They may have the work of the student'''
    return [path for path in script_paths(config_path, script) if os.path.exists(path)]


# ---------- compound algorithms ----------

# FD. regular_blocks
# Signature: CONFIG -> {str: str}
def regular_blocks(config):
    '''The code that replaces each <<mark>> of the regular template'''
    return {
        "<<embed_game_objects>>":
            lists_code(config) + f"{INDENT}self.all_game_objects = ({names_code(config)})\n",
    }


# FD. agent_blocks
# Signature: CONFIG -> {str: str}
def agent_blocks(config):
    '''The code that replaces each <<mark>> of the templates with agents, whatever their brain is
    Algorithm:
        take the classes that don't depend on the brain from their own templates
        separate the lists that are kept between games (so agents remember) from those built again
        write each group in its own block
    '''
    kept = {name: objects for name, objects in config.items() if is_kept(name)}
    rebuilt = {name: objects for name, objects in config.items() if not is_kept(name)}
    return {
        "<<game_object>>": read_template("game_object.txt"),
        "<<other_objects>>": read_template("other_objects.txt"),
        "<<embed_static_game_objects>>":
            lists_code(kept) + f"{INDENT}self.static_game_objects = [{names_code(kept)}]\n",
        "<<embed_dynamic_game_objects>>":
            lists_code(rebuilt)
            + f"{INDENT}self.all_game_objects = self.static_game_objects + [{names_code(rebuilt)}]\n",
    }


BLOCKS = {REGULAR: regular_blocks, RL: agent_blocks, LLM: agent_blocks}


# FD. export
# Signature: str, SCRIPT -> [str, ...]
def export(config_path, script):
    '''Write the script for a saved project, next to its json file. Existing files are replaced,
    so check existing_scripts first
    Algorithm:
        read the CONFIG
        for each file of the SCRIPT:
            read its template
            replace each <<mark>> with its block of code
            write the file
        return the paths of the files, starting with the one to run
    '''
    with open(config_path) as json_file:
        config = json.load(json_file)
    blocks = BLOCKS[script](config)
    paths = script_paths(config_path, script)
    for path, template_name in zip(paths, SCRIPT_FILES[script].values()):
        code = read_template(template_name)
        for mark, block in blocks.items():
            code = code.replace(mark, block)
        with open(path, "w", encoding="utf-8") as script_file:
            script_file.write(code)
    return paths
