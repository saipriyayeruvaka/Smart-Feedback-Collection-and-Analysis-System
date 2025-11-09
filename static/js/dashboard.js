async function loadSummary() {
  try {
    const res = await fetch('/api/summary');
    if (!res.ok) {
      document.getElementById('recentList').innerHTML = '<li class="flash danger">Access denied or server error</li>';
      return;
    }
    const data = await res.json();

    // Chart
    const ctx = document.getElementById('sentimentChart').getContext('2d');
    const counts = [data.positive || 0, data.negative || 0, data.neutral || 0];
    if (window.sentChart) {
      window.sentChart.data.datasets[0].data = counts;
      window.sentChart.update();
    } else {
      window.sentChart = new Chart(ctx, {
        type: 'pie',
        data: {
          labels: ['Positive','Negative','Neutral'],
          datasets: [{ data: counts, backgroundColor: ['#10b981','#ef4444','#6b7280'] }]
        }
      });
    }

    // Recent
    const list = document.getElementById('recentList');
    list.innerHTML = '';
    (data.latest || []).forEach(fb => {
      const li = document.createElement('li');
      li.innerHTML = `<div><strong>${fb.name || 'Guest'}</strong> <span class="muted">&lt;${fb.email || '—'}&gt; — ${new Date(fb.timestamp).toLocaleString()}</span></div>
                      <div class="muted">${fb.message}</div>
                      <div>Sentiment: <strong>${fb.sentiment}</strong> (score: ${fb.score.toFixed(3)})</div>`;
      list.appendChild(li);
    });

  } catch (err) {
    console.error(err);
  }
}
window.onload = loadSummary;
