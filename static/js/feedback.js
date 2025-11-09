document.getElementById('feedbackForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const nameEl = document.getElementById('name');
  const emailEl = document.getElementById('email');
  const messageEl = document.getElementById('message');
  const typeSel = document.getElementById('typeSelect');

  const payload = {
    name: nameEl ? nameEl.value.trim() : null,
    email: emailEl ? emailEl.value.trim() : null,
    message: messageEl.value.trim(),
    type: typeSel ? typeSel.value : 'general'
  };

  if (!payload.message) {
    alert('Please write your feedback.');
    return;
  }

  const btn = document.getElementById('submitBtn');
  btn.disabled = true;
  btn.innerText = 'Submitting...';

  try {
    const res = await fetch('/api/feedback', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    const resultEl = document.getElementById('result');
    if (res.ok) {
      resultEl.innerHTML = `<div class="flash success">Saved — Sentiment: <strong>${data.feedback.sentiment}</strong> (score: ${data.feedback.score.toFixed(3)})</div>`;
      messageEl.value = '';
    } else {
      resultEl.innerHTML = `<div class="flash danger">Error: ${data.error || 'Could not save'}</div>`;
    }
  } catch (err) {
    document.getElementById('result').innerHTML = `<div class="flash danger">Network error</div>`;
  } finally {
    btn.disabled = false;
    btn.innerText = 'Submit';
  }
});
