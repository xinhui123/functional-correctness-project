"""Render/check all nine current prompts locally, without API access or physics."""
import argparse
from contextlib import chdir
import json
from pathlib import Path

import buildarena_one_shot_matrix as generation


def render(check=False):
    directory = generation.prompts.ASSETS / 'rendered'
    if not check:
        directory.mkdir(parents=True, exist_ok=True)
    count = 0
    with chdir(generation.BASE):
        import yaml
        config = yaml.safe_load((generation.BASE/'prompt.yaml').read_text(encoding='utf-8'))
        _, Blocks, _, _ = generation.single.upstream()
        inventory = Blocks()()
        for category in generation.CATEGORIES:
            for level in generation.LEVELS:
                text, _, _ = generation.task_prompt(category, level)
                raw = generation.prompts.source_roles(config, category == 'transport')
                _, audit = generation.prompts.engineering_sections(raw, inventory)
                audit.update(category=category, level=level, version=generation.prompts.VERSION)
                # Portable provenance here; absolute dependency hashes go into run manifests.
                audit['source_prompt_sha256'] = generation.prompts.file_hash(generation.BASE/'prompt.yaml')
                outputs = {
                    directory/f'{category}_{level}.md': text + '\n',
                    directory/f'{category}_{level}.audit.json': json.dumps(audit, indent=2, ensure_ascii=False) + '\n',
                }
                for path, content in outputs.items():
                    if check:
                        if not path.exists() or path.read_text(encoding='utf-8') != content:
                            raise ValueError('Rendered prompt out of date: ' + str(path))
                    else:
                        path.write_text(content, encoding='utf-8')
                count += 1
    print(f'{"Verified" if check else "Rendered"} {count} settings; {generation.prompts.VERSION}; no API/physics calls.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify saved renders without changing them.')
    render(parser.parse_args().check)
