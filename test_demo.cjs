const fs=require('fs'),vm=require('vm'),assert=require('assert');
const nodes={};const document={querySelector(k){return nodes[k]??={value:""};}};
const script=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0];
vm.runInNewContext(script+`
assert($('article').innerHTML.includes('Connect Calendly'));
chooseModel(1);go(1);assert.equal(step,0);assert.throws(()=>codeForWindow());assert($('article').innerHTML.includes('Mapping blocked'));
chooseModel(2);assert(!blocked());setSource('https://bad.example');go(1);assert.equal(step,0);
setSource(OPENAPI);assert(!blocked());checkDoc(sample);
sample.paths['/scheduled_events'].get.parameters=[];assert.throws(()=>checkDoc(sample));
reset();go(1); go(2);go(3);go(4);assert.equal(step,3);
for(const m of ['401','bad']){mode=m;execute();go(4);assert.equal(step,3);assert(result.why);assert.equal(result.rows.length,0)}
for(const m of ['normal','429']){mode=m;execute();assert.equal(result.rows.filter(x=>x[1]==='Review').length,12)}
go(4);toggle();$('#person').value='Test';approve();assert(!approved);assert(unsafe);toggle();approve();assert.equal(approved,'Test');go(2);assert(!result);assert(!approved);reset();assert.throws(()=>checkDoc({}));assert(!policy(D.plan));days=14;assert(runTest('bad').why);assert(codeForWindow().includes('timedelta(days=14)'));assert.equal(runTest('normal').rows.filter(r=>r[1]==='Review').length,33);days=30;assert.equal(runTest('normal').rows.filter(r=>r[1]==='Review').length,17);
`,{document,assert,sample:JSON.parse(fs.readFileSync('example.json','utf8'))});console.log('PASS · Node logic checks with stub DOM · model rejection, URL gate, upload, navigation, 401, partial page, normal, 429, unsafe plan, approval, reset, invalid input')
