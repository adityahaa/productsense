'use strict';

async function mountDecisionReview(host, base, hasModel) {
  const box=document.createElement('section');
  box.className='decision-review';
  host.append(box);
  const state=await api(base+'decisions');
  if(!box.isConnected)return;
  const history = (data) => data.history.map(d=>'<li><strong>'+esc(d.disposition)+'</strong> · v'+esc(d.version)+
    (d.version===data.version && d.analysis_revision===data.analysis_revision ? ' · current basis' : ' · earlier basis')+
    '<p>'+esc(d.rationale)+'</p>'+(d.correction?'<p>Correction requested: '+esc(d.correction)+'</p>':'')+'</li>').join('');
  box.innerHTML='<h4>Requirement review</h4>'+
    (hasModel?'<button type="button" class="btn btn-secondary" data-clauses>Compare clauses across citations</button><div data-results aria-live="polite"></div>':'')+
    '<p>Save your judgement for this PRD version. Apply wording changes separately in the editor.</p>'+
    '<form><label>Decision<select name="disposition"><option>needs investigation</option><option>accept evidence</option><option>reject evidence</option><option>request correction</option><option>approve as proposal</option></select></label>'+
    '<label>Rationale<textarea name="rationale" required maxlength="1500"></textarea></label>'+
    '<label>Proposed correction<textarea name="correction" maxlength="1500"></textarea></label>'+
    '<button class="btn btn-secondary">Save review</button><p role="status"></p></form>'+
    '<h4>Review history</h4><ul data-history>'+history(state)+'</ul>';
  function suggestion(label,endpoint,format){
    const button=document.createElement('button'),message=document.createElement('p');
    button.type='button';button.className='btn btn-secondary';button.textContent=label;
    box.append(button,message);message.setAttribute('role','status');
    button.onclick=async()=>{button.disabled=true;message.textContent='Computing locally…';
      try{const result=await api(base+endpoint,{method:'POST'});
        if(result.version!==state.version)throw Error('Version changed. Reopen the review.');
        message.textContent=format(result);
      }catch(error){message.textContent=error.message;}finally{button.disabled=false;}
    };
  }
  for(const id of state.report_sources||[])suggestion('Find reports related to '+id,'similar-reports/'+encodeURIComponent(id),r=>
    r.reports.map(x=>x.id+' · '+x.text).join(' | ')||'No other candidate reports.');
  for(const id of state.writer_sources||[])suggestion('Draft a proposal from '+id,'proposal/'+encodeURIComponent(id),
    r=>'Proposal: '+r.requirement+' ['+r.source_id+'] · Acceptance: '+r.acceptance+' · Source assigned by the server. Semantic support awaits review.');
  if(state.neighbours_enabled)suggestion('Find related requirements','neighbours',r=>r.candidates.length?
    'Closest wording by local embedding: '+r.candidates.map(x=>x.id).join(', ')+'. Inspect these for possible impact.':'No other requirements.');
  let previous=state.history[0]?.id||0;
  const form=box.querySelector('form');
  form.onsubmit=async e=>{
    e.preventDefault();
    const button=form.querySelector('button'), status=form.querySelector('[role=status]');
    button.disabled=true;
    try {
      const input=Object.fromEntries(new FormData(form));
      const data=await api(base+'decisions',{method:'POST',body:JSON.stringify({...input,version:state.version,analysis_revision:state.analysis_revision,previous_id:previous})});
      previous=data.history[0].id;
      box.querySelector('[data-history]').innerHTML=history(data);
      form.reset(); status.textContent='Review saved for version '+data.version+'.';
    } catch(error) {
      status.textContent=error.message;
      if(error.status===409)delete host.closest('details').dataset.loaded;
    } finally {button.disabled=false;}
  };
  const clauses=box.querySelector('[data-clauses]');
  if(clauses)clauses.onclick=async()=>{
    const result=box.querySelector('[data-results]');
    clauses.disabled=true;result.textContent='Comparing clauses locally…';
    try{
      const data=await api(base+'clauses',{method:'POST'});
      if(data.version!==state.version)throw Error('The saved version changed. Reopen the review.');
      result.innerHTML='<p><strong>Model suggestion: '+esc(data.status)+'</strong></p><p>'+esc(data.reason)+'</p>'+
        data.clauses.map(c=>'<p>'+esc(c.text)+' · '+esc(c.status)+'</p><ul>'+c.sources.map(s=>'<li>'+esc(s.id)+' · '+esc(s.label)+' · '+esc(s.reason)+'</li>').join('')+'</ul>').join('');
    }catch(error){result.textContent=error.message;}finally{clauses.disabled=false;}
  };
}

function mountWorkspaces(){
  const details=document.createElement('details');
  details.className='card';
  details.innerHTML='<summary>Open a saved workspace</summary><div class="card-body" aria-live="polite"></div>';
  document.querySelector('#main').append(details);
  details.ontoggle=async()=>{
    if(!details.open)return;
    const out=details.lastElementChild;
    out.textContent='Reading your workspaces…';
    try{
      const data=await api('/api/workspaces');
      out.innerHTML=data.workspaces.map(w=>'<p><button type="button" class="btn btn-secondary" data-id="'+esc(w.id)+'">'+esc(w.product||'Untitled product')+' · '+esc(w.status)+' · '+esc(w.id.slice(0,8))+'</button></p>').join('')||'No saved workspaces for this browser.';
      out.querySelectorAll('button').forEach(b=>b.onclick=()=>{
        if(dirty){toast('Save your current edits before switching.',true);return;}
        storage.set('productsense-session',b.dataset.id);location.reload();
      });
    }catch(error){out.textContent=error.message+' Close and reopen to retry.';}
  };
}
function mountPriority(){
  const opportunity=session.opportunities.find(o=>o.id===selected)||session.opportunities[0];
  if(!opportunity)return;
  const details=document.createElement('details');
  details.className='card';
  details.innerHTML='<summary>Compare PM estimates and related reports</summary><div class="card-body"></div>';
  document.querySelector('#main').append(details);
  const url='/api/sessions/'+encodeURIComponent(session.id)+'/priority-scenario';
  details.ontoggle=async()=>{
    if(!details.open)return;
    const out=details.lastElementChild;
    try{
      const data=await api(url);
      const row=data.ranking.find(r=>r.op===opportunity.id);
      if(!row)return;
      const e=row.estimate||{};
      const number=(k,label,step,min,max)=>'<label>'+label+'<input type="number" name="'+k+'" required step="'+step+'" min="'+min+'" max="'+max+'" value="'+esc(e[k]??'')+'"></label>';
      const related=(opportunity.related_candidates||[]).map(id=>session.feedback.find(r=>r.id===id)).filter(Boolean);
      out.innerHTML='<h3>'+esc(row.title)+'</h3>'+related.map(r=>'<p>Related report to inspect: '+esc(r.id)+' · '+esc(r.text)+'</p>').join('')+
      '<p>RICE = reach × impact × confidence fraction ÷ effort. Values are PM estimates.</p><form>'+
      number('reach','People reached in 90 days',1,0,1000000000)+number('effort','Effort in person-months','any',0.000001,10000)+number('confidence','Confidence (%)','any',0,100)+
      '<label>Impact<select name="impact">'+[.25,.5,1,2,3].map(x=>'<option '+(x===e.impact?'selected':'')+'>'+x+'</option>').join('')+'</select></label><label>Scope category<select name="category">'+['Must','Should','Could',"Won\'t"].map(x=>'<option '+(x===e.category?'selected':'')+'>'+esc(x)+'</option>').join('')+'</select></label><label>Basis<textarea required maxlength="1000" name="rationale">'+esc(e.rationale||'')+'</textarea></label><button>Save estimates</button></form>'+
      '<ul>'+data.ranking.map(r=>'<li>'+esc(r.title)+' · '+(r.estimate?esc(r.estimate.score.toFixed(2)):'Unknown')+'</li>').join('')+'</ul>';
      out.querySelector('form').onsubmit=async ev=>{
        ev.preventDefault();const body=Object.fromEntries(new FormData(ev.target));
        for(const k of ['impact','reach','effort','confidence'])body[k]=Number(body[k]);
        try{await api(url+'/'+encodeURIComponent(row.op),{method:'POST',body:JSON.stringify({...body,analysis_revision:data.analysis_revision,previous_id:row.previous_id})});await details.ontoggle();}catch(err){toast(err.message,true);}
      };
    }catch(err){out.textContent=err.message;}
  };
}
