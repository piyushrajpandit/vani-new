"""Text-only Gemma pilot. Run from repository root with .venv-training."""
import argparse
import json
from pathlib import Path
import torch
from peft import LoraConfig, PeftModel, get_peft_model
from benchmark import load_model


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--refine', action='store_true')
    mode.add_argument('--grounded', action='store_true')
    mode.add_argument('--dialogue', action='store_true')
    mode.add_argument('--clarify', action='store_true')
    mode.add_argument('--changes', action='store_true')
    mode.add_argument('--turns', action='store_true')
    mode.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    stages = [args.refine, args.grounded, args.dialogue, args.clarify, args.changes, args.turns, args.verify]
    stage = stages.index(True) + 2 if any(stages) else 1
    version = f'v{stage}'
    if stage >= 3 and Path('.runtime/vani-' + version).exists():
        parser.error(f'{version} output already exists')
    torch.manual_seed(42)
    model, tok = load_model('gemma-3-4b-it')
    model.model.vision_tower = None
    torch.cuda.empty_cache()
    count = len(model.model.language_model.layers)
    targets = [f'language_model.layers.{i}.self_attn.{proj}_proj'
               for i in range(count - 8, count) for proj in ('q', 'v')]
    if version != 'v1':
        parent = f'v{stage-1}'
        model = PeftModel.from_pretrained(model, '.runtime/vani-' + parent, is_trainable=True)
    else:
        model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16,
                               target_modules=targets, task_type='CAUSAL_LM'))
    model.train()
    model.print_trainable_parameters()
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=2e-5 if stage >= 5 else 3e-5 if args.dialogue else 1e-4)
    rows = [json.loads(line)['messages'] for line in
            Path(f'ai/datasets/{version}.jsonl').read_text(encoding='utf8').splitlines()]
    out = Path('.runtime/vani-' + version)
    if args.verify:
        from verify import replay
        rows = replay(rows)
    if args.turns:
        from turns import replay
        rows = replay(rows)
    if args.changes:
        from changes import replay
        rows = replay(rows)
    if args.clarify:
        from clarify import replay
        rows = replay(rows)
    if args.dialogue:
        from dialogue import mix_replay
        rows = mix_replay(rows)
    batches = []
    for messages in rows:
        prefix = tok.apply_chat_template(messages[:-1], add_generation_prompt=True)
        ids = tok.apply_chat_template(messages)
        assert ids[:len(prefix)] == prefix and len(prefix) < len(ids) <= 256
        batches.append((ids, len(prefix)))
    losses = []
    for i in range(0, len(rows), 3):
        batch = batches[i:i+3]
        width = max(len(ids) for ids,_ in batch)
        x = torch.tensor([ids+[tok.pad_token_id]*(width-len(ids)) for ids,_ in batch], device='cuda')
        labels = x.clone()
        for j,(ids,prefix) in enumerate(batch):
            labels[j,:prefix] = -100
            labels[j,len(ids):] = -100
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda', dtype=torch.bfloat16):
            loss = model(input_ids=x, attention_mask=x.ne(tok.pad_token_id).long(),
                         labels=labels, use_cache=False).loss
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(params, 1., error_if_nonfinite=True)
        assert norm.item() > 0 and torch.isfinite(loss)
        opt.step()
        losses.append(loss.item())
        if len(losses) == 1 or len(losses)%25 == 0:
            print(i+len(batch), 'examples, recent mean loss', round(sum(losses[-25:])/len(losses[-25:]), 4), flush=True)
        if len(losses)%100 == 0:
            model.save_pretrained(out / str(len(losses)), save_embedding_layers=False)
    model.save_pretrained(out, save_embedding_layers=False)
    print('Saved', out, 'peak MiB', torch.cuda.max_memory_allocated() // 2**20)


if __name__ == '__main__':
    main()
