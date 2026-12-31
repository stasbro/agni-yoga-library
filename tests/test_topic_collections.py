import unittest,json
from pathlib import Path
from topic_collections import source_data,forum_url
from collection_recovery import load_collection_recoveries
ROOT=Path(__file__).resolve().parents[1]
class TopicCollectionTests(unittest.TestCase):
 def test_supplied_corpus_is_complete(self):
  data=source_data();self.assertEqual(sum(len(g['topics']) for g in data['sections']),214)
  self.assertEqual(sum(len(t['posts']) for g in data['sections'] for t in g['topics']),12659)
 def test_forum_links_reject_other_origins_and_executable_urls(self):
  self.assertEqual(forum_url('javascript:alert(1)'),'');self.assertEqual(forum_url('https://urusvati.group.evil/viewtopic.php?t=1'),'')
  self.assertTrue(forum_url('https://urusvati.group/viewtopic.php?p=4160#p4160'))

 def test_generated_collection_preserves_every_post_and_unique_passage(self):
  supplied=source_data();manifest=json.loads((ROOT/'dist/collection-index.json').read_text());total=0;passages=0;recovered=0;recovered_passages=0;recoveries=load_collection_recoveries()
  for section in supplied['sections']:
   for topic in section['topics']:
    actual=json.loads((ROOT/'dist/data/collections'/f"{topic['id']}.json").read_text())
    self.assertEqual([str(p['id']) for p in topic['posts']],[p['id'] for p in actual['posts']])
    for original,post in zip(topic['posts'],actual['posts']):
     expected={(t.get('path',''),p['text']) for r in original['references'] for t in r['targets'] for p in t.get('passages',[])}
     if not expected:
      records=recoveries.get(str(topic['id']),{}).get(post['id'],[])
      expected={(e['path'],e['text']) for e in records}
      recovered+=bool(records);recovered_passages+=len(records)
     self.assertEqual(expected,{(p['path'],p['text']) for p in post['excerpts']})
     self.assertEqual(post['forum'],original['forum']);passages+=len(post['excerpts'])
     for excerpt in post['excerpts']:
      if excerpt['path']:self.assertTrue((ROOT/'dist'/excerpt['path']/'index.html').is_file())
    total+=len(actual['posts'])
  self.assertEqual(total,12659);self.assertEqual(manifest['stats']['posts'],total);self.assertEqual(manifest['stats']['passages'],passages)

  self.assertEqual((recovered,recovered_passages),(28,34))
  self.assertEqual((manifest["stats"]["recoveredPosts"],manifest["stats"]["recoveredPassages"]),(recovered,recovered_passages))
