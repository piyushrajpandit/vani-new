"""Run with .venv-training Python from the repository root, one checkpoint per process."""
import argparse
import json
from pathlib import Path
import time

import torch
from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer

CASES = {
    'English': ('My leg hurts.', 'When can I see Dr Rao?', 'Book the second one.'),
    'Hindi': ('मेरे पैर में दर्द है।', 'डॉ. राव से कब मिल सकता हूँ?', 'दूसरा समय बुक कर दो।'),
    'Kannada': ('ನನ್ನ ಕಾಲು ನೋಯುತ್ತಿದೆ.', 'ಡಾ. ರಾವ್ ಅವರನ್ನು ಯಾವಾಗ ಭೇಟಿಯಾಗಬಹುದು?', 'ಎರಡನೇ ಸಮಯ ಬುಕ್ ಮಾಡಿ.'),
}
TASKS = [
    'Acknowledge the pain and offer to check doctor availability. No medical advice.',
    'Verified Dr Rao slots today: 16:30 and 17:15. Offer both exactly as written.',
    'Previous options: 16:30 and 17:15. Ask for confirmation of the selected time. Nothing booked.',
]


def load_model(name):
    path = Path('.runtime') / name
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    cls = AutoModelForImageTextToText if '4b' in name else AutoModelForCausalLM
    config = {}
    if '4b' in name:
        from transformers import AutoConfig
        cfg = AutoConfig.from_pretrained(path, local_files_only=True)
        # Match Transformers 4.53's Gemma module names for unquantized layers.
        quant = cfg.quantization_config
        quant['llm_int8_skip_modules'] = [
            key.replace('language_model.model.', 'model.language_model.')
            for key in quant['llm_int8_skip_modules']
        ]
        config['config'] = cfg
    model = cls.from_pretrained(path, **config, device_map={'': 0}, torch_dtype=torch.bfloat16,
                                local_files_only=True, attn_implementation='sdpa').eval()

    return model, tok


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('model', choices=['Qwen3-1.7B', 'gemma-3-4b-it'])
    parser.add_argument('--adapter')
    args = parser.parse_args()
    name = args.model
    model, tok = load_model(name)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter).eval()
        name += '-' + Path(args.adapter).name

    @torch.inference_mode()
    def generate(prompt, limit):
        ids = tok.apply_chat_template([dict(role='user', content=prompt)], tokenize=True,
                                      enable_thinking=False, add_generation_prompt=True,
                                      return_tensors='pt').to('cuda')
        torch.cuda.synchronize()
        start = time.perf_counter()
        seq = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids),
                             max_new_tokens=limit, do_sample=False, pad_token_id=tok.eos_token_id)
        torch.cuda.synchronize()
        elapsed = time.perf_counter() - start
        tokens = seq[0, ids.shape[1]:]
        return tok.decode(tokens, skip_special_tokens=True).strip(), round(elapsed, 2), len(tokens)

    generate('Hello', 3)
    torch.cuda.reset_peak_memory_stats()
    results = []
    for lang, questions in CASES.items():
        for i, question in enumerate(questions):
            prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                      f'under 20 words. {TASKS[i]} Do not invent facts. Caller: {question}')
            reply, seconds, length = generate(prompt, 64)
            row = dict(language=lang, question=question, prompt=prompt, reply=reply,
                       seconds=seconds, tokens=length, short=0 < len(reply.split()) < 20,
                       peak_mib=round(torch.cuda.max_memory_allocated()/2**20))
            results.append(row)
            print(lang, seconds, row['peak_mib'], reply, flush=True)
    Path(f'ai/{name}.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
