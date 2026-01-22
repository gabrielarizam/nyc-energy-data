document.addEventListener('DOMContentLoaded', () => {
    const analyzeBtn = document.getElementById('analyzeBtn');
    const searchInput = document.getElementById('searchInput');
    const statusBox = document.getElementById('statusBox');
    const dashboard = document.getElementById('dashboard');
    const emptyState = document.getElementById('emptyState');
    const loader = document.getElementById('loader');
    const markdownContent = document.getElementById('markdown-content');
    const downloadBtn = document.getElementById('downloadBtn');

    // State
    let fuelChartInstance = null;
    let ghgChartInstance = null;
    let currentRawReport = "";

    analyzeBtn.addEventListener('click', handleAnalyze);

    downloadBtn.addEventListener('click', () => {
        if (!currentRawReport) {
            alert("No report available. Please generate a report first.");
            return;
        }

        try {
            const blob = new Blob([currentRawReport], { type: 'text/markdown' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `Discovery_Report_${new Date().toISOString().split('T')[0]}.md`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);

            // Visual confirmation
            const originalText = downloadBtn.innerText;
            downloadBtn.innerText = "Downloaded!";
            setTimeout(() => downloadBtn.innerText = originalText, 2000);

        } catch (e) {
            alert("Download failed: " + e.message);
        }
    });

    async function handleAnalyze() {
        const query = searchInput.value.trim();
        const research = true; // Always on per request

        if (!query) {
            statusBox.textContent = "Please enter a value.";
            statusBox.style.color = "#ef4444";
            return;
        }

        // UI State: Loading
        let msg = `Analyzing: ${query}...`;
        // if (research) msg += " (Deep Research Active)"; // It is always active now
        statusBox.textContent = msg;
        statusBox.style.color = "#e0e0e0";
        emptyState.classList.add('hidden');
        dashboard.classList.add('hidden');
        loader.classList.remove('hidden');

        try {
            // Build URL - Single query param
            let url = `/api/analyze?query=${encodeURIComponent(query)}&research=${research}`;

            const res = await fetch(url);
            const data = await res.json();

            if (!res.ok) {
                throw new Error(data.detail || "Analysis failed");
            }

            if (data.error) {
                throw new Error(data.error);
            }

            renderDashboard(data);
            statusBox.textContent = "Analysis complete.";
            statusBox.style.color = "#10b981";

        } catch (err) {
            statusBox.textContent = `Error: ${err.message}`;
            statusBox.style.color = "#ef4444";
            loader.classList.add('hidden');
        }
    }

    function renderDashboard(data) {
        loader.classList.add('hidden');
        dashboard.classList.remove('hidden');

        // Unhide side inputs - REMOVED (moved to dashboard card which is shown with dashboard)
        // document.getElementById('side-inputs').classList.remove('hidden');

        const profile = data.profile;
        const report = data.report;

        // Store raw report for download
        currentRawReport = report;

        // 1. Populate Stats
        document.getElementById('val_eui').textContent = profile.site_eui ? profile.site_eui.toFixed(1) : '-';
        document.getElementById('val_score').textContent = profile.energy_star_score ? parseInt(profile.energy_star_score) : '-';
        document.getElementById('val_gfa').textContent = profile.dof_gross_floor_area ? parseInt(profile.dof_gross_floor_area).toLocaleString() : '-';

        // 2. Populate Sidebar Inputs
        const gfa = parseFloat(profile.dof_gross_floor_area || 0);
        document.getElementById('inp_use').textContent = profile.property_use_type || '-';
        document.getElementById('inp_gfa').textContent = gfa.toLocaleString();

        const kbtu_elec = profile.electricity_kbtu || 0;
        const kbtu_gas = profile.natural_gas_kbtu || 0;
        const kbtu_steam = profile.district_steam_kbtu || 0;
        const kbtu_oil = profile.fuel_oil_kbtu || 0;

        // Conversions (approximate)
        document.getElementById('inp_elec').textContent = (kbtu_elec / 3.412).toLocaleString(undefined, { maximumFractionDigits: 0 });
        document.getElementById('inp_gas').textContent = (kbtu_gas / 100).toLocaleString(undefined, { maximumFractionDigits: 0 });
        document.getElementById('inp_steam').textContent = (kbtu_steam / 1194).toLocaleString(undefined, { maximumFractionDigits: 0 });
        document.getElementById('inp_oil').textContent = (kbtu_oil / 138).toLocaleString(undefined, { maximumFractionDigits: 0 });

        // 3. Populate Loaded Summary
        let summaryHtml = `
            <p><strong>Property Name:</strong> ${profile.property_name || 'N/A'}</p>
            <p><strong>BBL:</strong> ${profile.bbl || 'N/A'} | <strong>BIN:</strong> ${profile.bin || 'N/A'}</p>
            <p><strong>Address:</strong> ${profile.address || 'N/A'}</p>
            <p><strong>Year Built:</strong> ${profile.year_built || 'N/A'}</p>
            <p><strong>Tax Lot GFA:</strong> ${gfa.toLocaleString()} sq. ft.</p>
            <p><strong>Audit Status:</strong> ${profile.audit_status || 'N/A'}</p>
        `;
        document.getElementById('loaded-summary-text').innerHTML = summaryHtml;

        // 4. Render Markdown Report
        markdownContent.innerHTML = marked.parse(report);

        // 5. Render Charts
        renderCharts(profile);

        // 6. Render LL97 Table (Expanded)
        renderLL97Table(profile);

        // 7. Render LL87 Table (ECMs)
        renderLL87Table(profile);
    }

    function renderCharts(profile) {
        // Prepare Data
        const elec = profile.electricity_kbtu || 0;
        const gas = profile.natural_gas_kbtu || 0;
        const steam = profile.district_steam_kbtu || 0;
        const oil = profile.fuel_oil_kbtu || 0;

        const fuelData = {
            labels: ['Electricity', 'Natural Gas', 'District Steam', 'Fuel Oil'],
            datasets: [{
                data: [elec, gas, steam, oil],
                backgroundColor: ['#3b82f6', '#f59e0b', '#10b981', '#ef4444'],
                borderWidth: 0
            }]
        };

        // Destroy old instances
        if (fuelChartInstance) fuelChartInstance.destroy();

        // Create New Charts
        const ctxFuel = document.getElementById('fuelChart').getContext('2d');
        fuelChartInstance = new Chart(ctxFuel, {
            type: 'doughnut',
            data: fuelData,
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'right', labels: { color: '#374151' } },
                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                const label = context.label || '';
                                const value = context.raw || 0;
                                const total = context.chart.data.datasets[0].data.reduce((a, b) => a + b, 0);
                                const percentage = total > 0 ? ((value / total) * 100).toFixed(1) + '%' : '0%';
                                return `${label}: ${value.toLocaleString()} kBtu (${percentage})`;
                            }
                        }
                    }
                }
            }
        });
    }

    function renderLL97Table(profile) {
        if (!profile.ll97) return;
        const ll97 = profile.ll97;
        const tbody = document.getElementById('ll97Table').querySelector('tbody');
        tbody.innerHTML = ''; // prevent accumulation

        // Helpers
        const fmtNum = (n) => n ? n.toLocaleString(undefined, { maximumFractionDigits: 0 }) : '-';
        const fmtCur = (n) => n ? n.toLocaleString(undefined, { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }) : '$0';

        // Periods to display
        const periods = ['2024', '2030', '2035', '2040', '2050'];

        // Only use periods that exist in data
        const validPeriods = periods.filter(p => ll97[p]);

        // Row 1: Emissions (tCO2e/yr)
        const trEmissions = document.createElement('tr');
        trEmissions.innerHTML = `<td>Emissions <span class="unit">(tCO2e/yr)</span></td>`;
        validPeriods.forEach(p => {
            let emiss = profile.ll97[p].ghg_val;
            // Fallback if missing
            if (emiss === undefined || emiss === null) emiss = profile.ghg_emissions || 0;
            trEmissions.innerHTML += `<td style="font-weight:500">${fmtNum(emiss)}</td>`;
        });

        // Row 2: Threshold (tCO2e/yr) - Orange
        const trLimit = document.createElement('tr');
        trLimit.innerHTML = `<td style="color:#fdba74">Threshold <span class="unit">(tCO2e/yr)</span></td>`;
        validPeriods.forEach(p => {
            trLimit.innerHTML += `<td class="limit-val" style="color:#fb923c; font-weight:600">${fmtNum(ll97[p].limit_total_tons)}</td>`;
        });

        // Row 3: Est Penalty ($/yr)
        const trPenalty = document.createElement('tr');
        trPenalty.innerHTML = `<td>Est Penalty <span class="unit">($/yr)</span></td>`;
        validPeriods.forEach(p => {
            const pen = ll97[p].penalty;
            const style = pen > 0 ? '' : 'color: #d1d5db;'; // Grey out $0
            const cls = pen > 0 ? 'bad' : '';
            trPenalty.innerHTML += `<td class="${cls}" style="${style}">${fmtCur(pen)}</td>`;
        });

        // Row 4: Status
        const trStatus = document.createElement('tr');
        trStatus.innerHTML = `<td>Status</td>`;
        validPeriods.forEach(p => {
            const stat = ll97[p].status;
            const cls = stat === 'Non-Compliant' ? 'bad' : 'good';
            trStatus.innerHTML += `<td class="${cls}" style="font-size:0.8em; font-weight:600">${stat}</td>`;
        });

        tbody.appendChild(trEmissions);
        tbody.appendChild(trLimit);
        tbody.appendChild(trPenalty);
        tbody.appendChild(trStatus);
    }

    function renderLL87Table(profile) {
        const tbody = document.getElementById('ll87Table').querySelector('tbody');
        tbody.innerHTML = '';

        if (!profile.ecms || profile.ecms.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding: 1rem; color: #949a9f;">No Energy Conservation Measures (ECMs) found in public records.</td></tr>';
            return;
        }

        profile.ecms.forEach(ecm => {
            const tr = document.createElement('tr');
            const cost = ecm.cost ? `$${ecm.cost.toLocaleString()}` : '-';
            const savings = ecm.savings_elec ? ecm.savings_elec : '-';

            tr.innerHTML = `
                <td>${ecm.name || 'Unknown Measure'}</td>
                <td>${ecm.status}</td>
                <td>${cost}</td>
                <td>${savings}</td>
            `;
            tbody.appendChild(tr);
        });
    }
});
