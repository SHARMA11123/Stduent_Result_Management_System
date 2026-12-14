document.addEventListener("DOMContentLoaded", () => {
  // Dismissible alerts
  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alertEl = btn.closest(".alert");
      if (alertEl) alertEl.remove();
    });
  });

  // Delete confirmation prompts
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    el.addEventListener("submit", (event) => {
      const msg = el.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(msg)) {
        event.preventDefault();
      }
    });
  });

  // Quick-fill demo student roll numbers on public lookup page
  const rollInput = document.getElementById("lookup-roll-input");
  const examSelect = document.getElementById("lookup-exam-select");
  document.querySelectorAll("[data-sample-roll]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (rollInput) {
        rollInput.value = btn.getAttribute("data-sample-roll") || "";
      }
      if (examSelect && !examSelect.value && examSelect.options.length > 1) {
        examSelect.selectedIndex = 1;
      }
    });
  });

  // Client-side table filter for students/subjects
  const liveFilterInput = document.querySelector("[data-table-filter]");
  if (liveFilterInput) {
    const targetSelector = liveFilterInput.getAttribute("data-table-filter");
    const rows = document.querySelectorAll(`${targetSelector} tbody tr`);
    liveFilterInput.addEventListener("input", () => {
      const term = liveFilterInput.value.trim().toLowerCase();
      rows.forEach((row) => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? "" : "none";
      });
    });
  }

  // Batch marks entry: live validation & row total/percentage calculation
  const marksTable = document.getElementById("marks-entry-table");
  if (marksTable) {
    const computeRow = (row) => {
      const inputs = row.querySelectorAll(".marks-input");
      let obtained = 0;
      let maxTotal = 0;
      let filledCount = 0;
      let allPass = true;

      inputs.forEach((input) => {
        const max = parseFloat(input.dataset.max || "100");
        const pass = parseFloat(input.dataset.pass || "35");
        const raw = input.value.trim();
        input.classList.remove("invalid-mark");

        if (raw !== "") {
          const val = parseFloat(raw);
          if (Number.isNaN(val) || val < 0 || val > max) {
            input.classList.add("invalid-mark");
            allPass = false;
          } else {
            obtained += val;
            maxTotal += max;
            filledCount += 1;
            if (val < pass) allPass = false;
          }
        }
      });

      const totalCell = row.querySelector(".row-total");
      const pctCell = row.querySelector(".row-pct");
      const statusCell = row.querySelector(".row-status");

      if (filledCount === 0 || maxTotal === 0) {
        if (totalCell) totalCell.textContent = "—";
        if (pctCell) pctCell.textContent = "—";
        if (statusCell) statusCell.innerHTML = '<span class="badge badge-neutral">Pending</span>';
      } else {
        const pct = ((obtained / maxTotal) * 100).toFixed(1);
        if (totalCell) totalCell.textContent = `${obtained.toFixed(1)} / ${maxTotal}`;
        if (pctCell) pctCell.textContent = `${pct}%`;
        if (statusCell) {
          statusCell.innerHTML = allPass
            ? '<span class="badge badge-pass">PASS</span>'
            : '<span class="badge badge-fail">FAIL</span>';
        }
      }
    };

    marksTable.querySelectorAll("tbody tr").forEach((row) => {
      computeRow(row);
      row.querySelectorAll(".marks-input").forEach((input) => {
        input.addEventListener("input", () => computeRow(row));
      });
    });

    const marksForm = document.getElementById("marks-entry-form");
    if (marksForm) {
      marksForm.addEventListener("submit", (event) => {
        const invalid = marksTable.querySelector(".invalid-mark");
        if (invalid) {
          event.preventDefault();
          invalid.focus();
          alert("Please fix highlighted marks (must be between 0 and subject max marks).");
        }
      });
    }
  }

  // Dashboard Canvas Bar Chart (zero external dependencies)
  const chartCanvas = document.getElementById("subjectChart");
  const chartDataEl = document.getElementById("subject-chart-data");
  if (chartCanvas && chartDataEl) {
    let data = [];
    try {
      data = JSON.parse(chartDataEl.textContent || "[]");
    } catch (_) {
      data = [];
    }
    const ctx = chartCanvas.getContext("2d");
    if (ctx && data.length > 0) {
      const width = chartCanvas.width;
      const height = chartCanvas.height;
      ctx.clearRect(0, 0, width, height);

      const padLeft = 48;
      const padBottom = 36;
      const padTop = 20;
      const plotW = width - padLeft - 20;
      const plotH = height - padTop - padBottom;

      // Grid lines
      ctx.strokeStyle = "#e2e8f0";
      ctx.fillStyle = "#64748b";
      ctx.font = "12px Segoe UI, sans-serif";
      for (let pct = 0; pct <= 100; pct += 25) {
        const y = padTop + plotH - (pct / 100) * plotH;
        ctx.beginPath();
        ctx.moveTo(padLeft, y);
        ctx.lineTo(width - 15, y);
        ctx.stroke();
        ctx.fillText(`${pct}%`, 8, y + 4);
      }

      const barSlot = plotW / data.length;
      const barW = Math.min(44, barSlot * 0.55);

      data.forEach((item, idx) => {
        const avgPct = item.max_marks ? (item.avg_marks / item.max_marks) * 100 : 0;
        const barH = (Math.min(100, avgPct) / 100) * plotH;
        const x = padLeft + idx * barSlot + (barSlot - barW) / 2;
        const y = padTop + plotH - barH;

        ctx.fillStyle = avgPct >= 50 ? "#2563eb" : "#ef4444";
        ctx.fillRect(x, y, barW, barH);

        ctx.fillStyle = "#0f172a";
        ctx.textAlign = "center";
        ctx.fillText(`${avgPct.toFixed(0)}%`, x + barW / 2, y - 5);
        ctx.fillStyle = "#475569";
        ctx.fillText(item.code, x + barW / 2, height - 12);
      });
    }
  }
});
