(function () {
  const $ = (id) => document.getElementById(id);
  const form = $('symptom-form'), viewForm = $('view-form');
  const formMsg = $('form-message'), tableMsg = $('table-message');
  const table = $('log-table'), tbody = table.querySelector('tbody');
  const submitBtn = $('submit-btn');

  function getCookie(name) {
    const m = document.cookie.match('(?:^|; )' + name + '=([^;]*)');
    return m ? decodeURIComponent(m[1]) : '';
  }

  function show(el, text, kind) {
    el.innerHTML = '';
    if (!text) return;
    const d = document.createElement('div');
    d.className = 'msg ' + kind;
    d.textContent = text;
    el.appendChild(d);
  }

  const LAST_KEY = 'lastPatientId';
  // Message with one button per choice. Nothing is switched without a click.
  function ask(el, text, choices) {
    show(el, text, 'info');
    choices.forEach(([label, action]) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'suggest';
      b.textContent = label;
      b.addEventListener('click', action);
      el.firstChild.appendChild(b);
    });
  }

  const url = (pid) => '/api/patients/' + encodeURIComponent(pid) + '/symptoms/';

  // Give up on a request after 10 seconds so the page never waits forever.
  const TIMEOUT_MS = 10000;
  const request = (target, options) => fetch(target, { ...options, signal: AbortSignal.timeout(TIMEOUT_MS) });

  async function parse(res) {
    try { return await res.json(); } catch (e) { return null; }
  }

  async function loadTrend(pid) {
    const box = $('trend-chart'), msg = $('trend-message'), range = $('trend-range');
    box.innerHTML = ''; range.textContent = ''; $('trend-state').textContent = ''; show(msg, '', 'info');
    try {
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
      const res = await request('/api/patients/' + encodeURIComponent(pid) + '/severity-trend/?tz=' + encodeURIComponent(tz));
      const data = await parse(res);
      if (!res.ok) return show(msg, (data && data.error) || 'Could not load the chart (' + res.status + ').', 'error');
      range.textContent = 'Patient ' + data.patient_id + ' · ' + data.start_date + ' to ' + data.end_date;
      if (!data.days.length) return show(msg, 'No entries in the last 30 days.', 'info');
      $('trend-state').textContent = window.SeverityChart.summary(data);
      window.SeverityChart.draw(box, data);
    } catch (e) {
      show(msg, 'Network error: could not load the chart.', 'error');
    }
  }

  async function loadLogs(pid) {
    try { sessionStorage.setItem(LAST_KEY, pid); } catch (e) {}
    show(tableMsg, 'Loading…', 'info');
    loadTrend(pid);
    try {
      const res = await request(url(pid));
      const data = await parse(res);
      if (!res.ok) {
        table.hidden = true;
        show(tableMsg, (data && data.error) || 'Server error (' + res.status + ').', 'error');
        return;
      }
      tbody.innerHTML = '';
      // Rendered in the order returned by the backend (ascending timestamp).
      data.symptoms.forEach((s) => {
        const tr = document.createElement('tr');
        const t = document.createElement('td');
        t.textContent = new Date(s.timestamp).toLocaleString();
        t.title = s.timestamp;
        const d = document.createElement('td'); d.textContent = s.symptom_description;
        const v = document.createElement('td');
        const badge = document.createElement('span');
        const level = window.SeverityChart.level(s.severity);
        badge.className = 'badge ' + level;
        badge.textContent = s.severity + ' · ' + level[0].toUpperCase() + level.slice(1);
        v.appendChild(badge);
        tr.append(t, d, v);
        tbody.appendChild(tr);
      });
      table.hidden = data.symptoms.length === 0;
      const none = 'No symptom logs found for patient "' + data.patient_id + '".';
      if (data.suggestions && data.suggestions.length) {
        ask(tableMsg, none + ' Did you mean:', data.suggestions.map((other) => [other, () => {
          $('view-patient-id').value = other;
          loadLogs(other);
        }]));
      } else {
        if (data.symptoms.length) show(tableMsg, '', 'info');
        else if (!/^pt-?[0-9]+$/i.test(data.patient_id)) {
          show(tableMsg, 'Invalid Patient ID "' + data.patient_id + '". Kindly check: it should be PT followed by a number, for example PT-1.', 'error');
        } else show(tableMsg, none + ' Kindly check the ID.', 'info');
      }
    } catch (e) {
      table.hidden = true;
      show(tableMsg, 'Network error: could not reach the server.', 'error');
    }
  }

  function setView(graph) {
    $('table-view').hidden = graph;
    $('trend').hidden = !graph;
    $('show-table').setAttribute('aria-pressed', String(!graph));
    $('show-graph').setAttribute('aria-pressed', String(graph));
  }
  $('show-table').addEventListener('click', () => setView(false));
  $('show-graph').addEventListener('click', () => setView(true));

  viewForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const pid = $('view-patient-id').value.trim();
    if (!pid) { table.hidden = true; $('trend-chart').innerHTML = ''; $('trend-range').textContent = ''; $('trend-state').textContent = ''; show($('trend-message'), 'Enter a patient ID and click View logs to see the chart.', 'info'); show(tableMsg, 'Enter a patient ID to view logs.', 'error'); return; }
    loadLogs(pid);
  });

  let confirmedNewId = ''; // ID the user chose to keep despite a similar one existing

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const pid = $('patient-id').value.trim();
    const desc = $('description').value;
    const sevRaw = $('severity').value.trim();
    if (!pid) return show(formMsg, 'Patient ID is required.', 'error');
    if (!/^pt-?[0-9]+$/i.test(pid)) return show(formMsg, 'Patient ID must be PT followed by a number, for example PT-1.', 'error');
    if (!desc.trim()) return show(formMsg, 'Symptom description is required.', 'error');
    if (!/^\d+$/.test(sevRaw) || +sevRaw < 1 || +sevRaw > 10) {
      return show(formMsg, 'Severity must be a whole number between 1 and 10.', 'error');
    }

    submitBtn.disabled = true;
    show(formMsg, 'Saving…', 'info');
    let sent = false; // once true, a failure no longer proves nothing was saved
    try {
      if (pid.toUpperCase() !== confirmedNewId) {
        const check = await request(url(pid));
        const found = await parse(check);
        if (!check.ok) {
          show(formMsg, ((found && found.error) || 'Server error (' + check.status + ').') + ' Entry was not saved.', 'error');
          return;
        }
        if (found.suggestions && found.suggestions.length) {
          const choices = found.suggestions.map((other) => ['Yes, save to ' + other, () => {
            $('patient-id').value = other;
            form.requestSubmit();
          }]);
          choices.push(['No, create ' + found.patient_id, () => {
            confirmedNewId = found.patient_id;
            form.requestSubmit();
          }]);
          ask(formMsg, 'Not saved yet. Did you mean ' + found.suggestions.join(' or ') + '?', choices);
          return;
        }
      }
      sent = true;
      const res = await request(url(pid), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken') },
        body: JSON.stringify({ symptom_description: desc, severity: parseInt(sevRaw, 10) }),
      });
      const data = await parse(res);
      if (!res.ok) {
        show(formMsg, (data && data.error) || 'Server error (' + res.status + '). Entry was not saved.', 'error');
        return;
      }
      // 201 means the entry was created, even if the reply body is unreadable.
      if (res.status !== 201) throw new Error('Unexpected reply');
      const savedId = (data && data.symptom && data.symptom.patient_id) || pid.toUpperCase();
      confirmedNewId = '';
      show(formMsg, 'Symptom saved for patient ' + savedId + '.', 'success');
      $('description').value = ''; $('severity').value = '';
      $('view-patient-id').value = savedId;
      await loadLogs(savedId);
    } catch (err) {
      show(formMsg, sent
        ? 'Could not confirm the entry was saved. Check the patient log before retrying.'
        : 'Network error: could not reach the server. Entry was not saved.', 'error');
    } finally {
      submitBtn.disabled = false;
    }
  });
  // Survive a page refresh in the same tab only; a fresh open starts with empty boxes.
  let last = '';
  try {
    localStorage.removeItem(LAST_KEY); // left over from an earlier version
    last = sessionStorage.getItem(LAST_KEY) || '';
  } catch (e) {}
  if (last) { $('view-patient-id').value = last; loadLogs(last); }
})();


