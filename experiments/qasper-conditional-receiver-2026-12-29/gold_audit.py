"""Audit the real pinned QASPER validation answers; no model or fabricated predictions."""
from pathlib import Path
from collections import Counter
import json, hashlib
import pyarrow.parquet as pq
F=Path(__file__).parent/'qasper-validation-06806e4.parquet'
sha=hashlib.sha256(F.read_bytes()).hexdigest(); assert sha=='089781b91c337d348dd9e8b57cc8adc100ed2d9cab84a6127402bcccf1559222'
rows=pq.read_table(F).to_pylist(); counts=Counter(); ann=Counter(); examples=[]
for p in rows:
 qas=p['qas']; assert len(qas['question'])==len(qas['answers'])==len(qas['question_id'])
 for q,aid in zip(qas['question_id'],qas['answers']):
  counts['questions']+=1; valid=[]; free=[]; kinds=set(); unans_count=0
  for a in aid['answer']:
   ann['annotations']+=1
   if a['unanswerable']:
    ann['unanswerable']+=1;unans_count+=1;continue
   ann['answerable']+=1
   if a['free_form_answer']:
    ann['free_form_present']+=1;free.append(a['free_form_answer']);valid.append(a['free_form_answer']);kinds.add('free_form')
   if a['extractive_spans']:
    ann['extractive_present']+=1;valid.append(' '.join(a['extractive_spans']));kinds.add('extractive')
   if a['yes_no'] is not None:
    ann['yes_no_present']+=1;valid.append('yes' if a['yes_no'] else 'no');kinds.add('yes_no')
   if not(a['free_form_answer'] or a['extractive_spans'] or a['yes_no'] is not None):ann['missing_all_forms']+=1
  if unans_count==len(aid['answer']):counts['all_unanswerable']+=1;continue
  counts['answerable_any_annotation']+=1
  if unans_count:counts['mixed_answerability']+=1
  if not free:counts['answerable_zero_golds_free_form_only']+=1
  if valid:counts['answerable_corrected_nonempty']+=1
  if not free and valid:
   counts['recovered_question_gold']+=1
   if len(examples)<4:examples.append({'id':q,'types':sorted(kinds),'n_gold':len(valid)})
  for k in sorted(kinds):counts['answerable_'+k]+=1
  if len(kinds)>1:counts['multiple_answer_types']+=1
report={'dataset':'allenai/qasper; validation parquet','revision':'06806e4608976fc2fac0a090ac425d5b2b29caf4','sha256':sha,'papers':len(rows),'counts':dict(counts),'annotation_counts':dict(ann),'examples_ids_only':examples,'scope':'Gold extraction/data audit only; no model inference, no accuracy comparison, no token count.'}
print(json.dumps(report,indent=2));(F.parent/'gold-audit.json').write_text(json.dumps(report,indent=2)+'\n')
