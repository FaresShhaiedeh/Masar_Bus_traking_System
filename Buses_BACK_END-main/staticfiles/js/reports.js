const REPORT_LIMITS = {
    buses: 1500,
    topRoutes: 8,
};

const reportSectionState = {
    routes: { loaded: false, isOpen: false },
    distance: { loadedPeriod: null, isOpen: false },
    frequency: { loadedPeriod: null, isOpen: false },
};

const tableLoadingState = {
    routes: false,
    distance: false,
    frequency: false,
};

function toArray(payload) {
    if (Array.isArray(payload)) return payload;
    if (payload && Array.isArray(payload.results)) return payload.results;
    return [];
}

function getLocale() {
    const lang = localStorage.getItem('language') || 'ar';
    return lang === 'en' ? 'en-US' : 'ar-EG';
}

function formatNumber(value) {
    const number = Number(value) || 0;
    return new Intl.NumberFormat(getLocale()).format(number);
}

function formatDecimal(value) {
    const number = Number(value) || 0;
    return new Intl.NumberFormat(getLocale(), { maximumFractionDigits: 1 }).format(number);
}

function formatPercent(value) {
    const number = Math.max(0, Math.min(100, Number(value) || 0));
    return `${formatDecimal(number)}%`;
}

function formatKm(value) {
    const number = Number(value) || 0;
    return `${formatDecimal(number)} كم`;
}

function formatMinutes(value) {
    if (value === null || value === undefined) return '--';
    const number = Number(value);
    if (!Number.isFinite(number)) return '--';
    return `${formatDecimal(number)} دقيقة`;
}

function setText(id, value) {
    const el = document.getElementById(id);
    if (el) {
        el.textContent = value;
    }
}

function showError(message) {
    const errorBox = document.getElementById('reports-error');
    if (errorBox) {
        errorBox.textContent = message;
        errorBox.classList.remove('hidden');
    }
}

function hideError() {
    const errorBox = document.getElementById('reports-error');
    if (errorBox) {
        errorBox.classList.add('hidden');
    }
}

function setActivePeriod(container, period) {
    if (!container) return;
    container.querySelectorAll('[data-period]').forEach((btn) => {
        btn.classList.toggle('is-active', btn.dataset.period === period);
    });
}

function getActivePeriod(containerId) {
    const container = document.getElementById(containerId);
    if (!container) return 'day';
    const active = container.querySelector('.is-active[data-period]');
    return active ? active.dataset.period : 'day';
}

function setupPeriodSwitch(containerId, onChange) {
    const container = document.getElementById(containerId);
    if (!container) return;
    const defaultPeriod = 'day';
    setActivePeriod(container, defaultPeriod);
    onChange(defaultPeriod);

    container.addEventListener('click', (event) => {
        const target = event.target.closest('[data-period]');
        if (!target) return;
        const period = target.dataset.period;
        if (!period) return;
        setActivePeriod(container, period);
        onChange(period);
    });
}

function setSectionOpen(sectionKey, isOpen) {
    reportSectionState[sectionKey].isOpen = isOpen;
}

function getSectionPanel(sectionKey) {
    return document.getElementById(`report-${sectionKey}-panel`);
}

function getTableLoadingOverlay(sectionKey) {
    return document.getElementById(`report-${sectionKey}-loading`);
}
function getSectionToggle(sectionKey) {
    return document.getElementById(`report-${sectionKey}-toggle`);
}

function getSectionKeyFromPanel(panel) {
    if (!panel || !panel.id) return null;
    const match = panel.id.match(/^report-(.+)-panel$/);
    return match ? match[1] : null;
}

function getCollapsibleHeight(panel) {
    const previousMaxHeight = panel.style.maxHeight;
    panel.style.maxHeight = 'none';
    const height = `${panel.scrollHeight}px`;
    panel.style.maxHeight = previousMaxHeight;
    return height;
}

function openPanel(panel) {
    if (!panel) return;
    panel.classList.remove('hidden');
    panel.style.maxHeight = '0px';
    panel.classList.add('is-open');
    requestAnimationFrame(() => {
        panel.style.maxHeight = getCollapsibleHeight(panel);
    });
}

function closePanel(panel) {
    if (!panel) return;
    panel.style.maxHeight = `${panel.scrollHeight}px`;
    requestAnimationFrame(() => {
        panel.classList.remove('is-open');
        panel.style.maxHeight = '0px';
    });
}

function syncPanelHeight(sectionKey) {
    const panel = getSectionPanel(sectionKey);
    if (!panel || panel.classList.contains('hidden') || !panel.classList.contains('is-open')) return;
    panel.style.maxHeight = getCollapsibleHeight(panel);
}

function updateSectionToggle(sectionKey) {
    const toggle = getSectionToggle(sectionKey);
    const panel = getSectionPanel(sectionKey);
    if (!toggle || !panel) return;

    const isOpen = reportSectionState[sectionKey].isOpen;
    const label = toggle.querySelector('[data-toggle-label]');
    const icon = toggle.querySelector('[data-toggle-icon]');
    toggle.setAttribute('aria-expanded', String(isOpen));
    if (label) {
        label.textContent = isOpen ? 'إخفاء الجدول' : 'عرض الجدول';
    }
    if (icon) {
        icon.classList.toggle('rotate-180', isOpen);
    }
}

function toggleSection(sectionKey) {
    const panel = getSectionPanel(sectionKey);
    if (!panel) return false;

    const isOpen = !panel.classList.contains('is-open');
    setSectionOpen(sectionKey, isOpen);
    if (isOpen) {
        openPanel(panel);
    } else {
        closePanel(panel);
    }
    updateSectionToggle(sectionKey);
    return isOpen;
}

function setTableLoading(sectionKey, isLoading) {
    tableLoadingState[sectionKey] = isLoading;
    const overlay = getTableLoadingOverlay(sectionKey);
    const panel = getSectionPanel(sectionKey);
    if (overlay) {
        overlay.classList.toggle('hidden', !isLoading);
    }
    if (panel && !panel.classList.contains('hidden') && panel.classList.contains('is-open')) {
        syncPanelHeight(sectionKey);
    }
}

function setupLazySection(sectionKey, loadFn, periodContainerId) {
    const toggle = getSectionToggle(sectionKey);
    const panel = getSectionPanel(sectionKey);
    const period = getActivePeriod(periodContainerId);
    if (!toggle || !panel) return;

    panel.classList.add('hidden');
    panel.style.maxHeight = '0px';
    updateSectionToggle(sectionKey);

    panel.addEventListener('transitionend', () => {
        if (!panel.classList.contains('is-open')) {
            panel.classList.add('hidden');
        }
    });

    toggle.addEventListener('click', async () => {
        const opened = toggleSection(sectionKey);
        if (opened) {
            const currentPeriod = getActivePeriod(periodContainerId);
            if (reportSectionState[sectionKey].loadedPeriod !== currentPeriod) {
                setTableLoading(sectionKey, true);
                await loadFn(currentPeriod);
                reportSectionState[sectionKey].loadedPeriod = currentPeriod;
                setTableLoading(sectionKey, false);
            }
        }
    });

    setupPeriodSwitch(periodContainerId, async (selectedPeriod) => {
        if (reportSectionState[sectionKey].isOpen) {
            setTableLoading(sectionKey, true);
            await loadFn(selectedPeriod);
            reportSectionState[sectionKey].loadedPeriod = selectedPeriod;
            setTableLoading(sectionKey, false);
        }
    });

    return period;
}

function setupLazyRoutesSection() {
    const toggle = getSectionToggle('routes');
    const panel = getSectionPanel('routes');
    if (!toggle || !panel) return;

    panel.classList.add('hidden');
    panel.style.maxHeight = '0px';
    updateSectionToggle('routes');

    panel.addEventListener('transitionend', () => {
        if (!panel.classList.contains('is-open')) {
            panel.classList.add('hidden');
        }
    });

    toggle.addEventListener('click', () => {
        const opened = toggleSection('routes');
        if (opened && !reportSectionState.routes.loaded) {
            setTableLoading('routes', true);
            renderTable(window.reportData || []);
            reportSectionState.routes.loaded = true;
            setTableLoading('routes', false);
        }
    });
}

function refreshRoutesSectionIfNeeded() {
    if (reportSectionState.routes.isOpen) {
        setTableLoading('routes', true);
        renderTable(window.reportData || []);
        reportSectionState.routes.loaded = true;
        setTableLoading('routes', false);
        syncPanelHeight('routes');
    }
}

function renderKPIs(data) {
    const grid = document.getElementById('report-kpi-grid');
    if (!grid) return;

    const kpis = [
        {
            title: 'إجمالي الحافلات',
            value: formatNumber(data.totalBuses),
            hint: `نشطة: ${formatNumber(data.activeBuses)}`,
            icon: 'directions_bus',
            tone: 'bg-blue-100 text-blue-600 dark:bg-blue-900/30',
        },
        {
            title: 'الحافلات الموزعة',
            value: formatNumber(data.assignedBuses),
            hint: `النسبة: ${formatPercent(data.assignedRate)}`,
            icon: 'assignment_turned_in',
            tone: 'bg-emerald-100 text-emerald-600 dark:bg-emerald-900/30',
        },
        {
            title: 'غير موزعة',
            value: formatNumber(data.unassignedBuses),
            hint: 'بحاجة لخطة إضافية',
            icon: 'report_problem',
            tone: 'bg-amber-100 text-amber-600 dark:bg-amber-900/30',
        },
        {
            title: 'عدد المسارات',
            value: formatNumber(data.totalRoutes),
            hint: `مسارات بمحطات: ${formatNumber(data.routesWithStops)}`,
            icon: 'route',
            tone: 'bg-indigo-100 text-indigo-600 dark:bg-indigo-900/30',
        },
        {
            title: 'متوسط المحطات',
            value: formatDecimal(data.avgStops),
            hint: 'لكل مسار نشط',
            icon: 'location_on',
            tone: 'bg-cyan-100 text-cyan-600 dark:bg-cyan-900/30',
        },
        {
            title: 'مسارات بدون محطات',
            value: formatNumber(data.routesWithoutStops),
            hint: 'تحتاج مراجعة',
            icon: 'remove_road',
            tone: 'bg-rose-100 text-rose-600 dark:bg-rose-900/30',
        },
    ];

    grid.innerHTML = kpis
        .map(
            (kpi, index) => `
            <div class="report-kpi-card appear-up" style="--delay: ${0.05 * index}s;">
                <div class="flex items-start justify-between">
                    <div>
                        <p class="text-sm text-gray-500 dark:text-gray-400">${kpi.title}</p>
                        <p class="text-3xl font-bold text-[#2C3E50] dark:text-white mt-2">${kpi.value}</p>
                        <p class="text-xs text-gray-400 mt-2">${kpi.hint}</p>
                    </div>
                    <div class="w-12 h-12 rounded-xl flex items-center justify-center ${kpi.tone}">
                        <span class="material-icons">${kpi.icon}</span>
                    </div>
                </div>
            </div>
        `
        )
        .join('');
}

function renderTopRoutes(containerId, rows, maxValue, valueLabel, barClass) {
    const container = document.getElementById(containerId);
    if (!container) return;

    if (!rows.length) {
        container.innerHTML = '<p class="text-sm text-gray-400">لا توجد بيانات كافية.</p>';
        return;
    }

    container.innerHTML = rows
        .map((row, index) => {
            const value = row[valueLabel];
            const percent = maxValue ? Math.round((value / maxValue) * 100) : 0;
            return `
            <div class="space-y-2">
                <div class="flex items-center justify-between text-sm">
                    <div class="flex items-center gap-2">
                        <span class="text-xs font-semibold text-gray-400">${index + 1}</span>
                        <span class="font-semibold text-[#2C3E50] dark:text-white">${row.route_name || 'مسار بدون اسم'}</span>
                    </div>
                    <span class="text-gray-500">${formatNumber(value)} ${row.unit}</span>
                </div>
                <div class="report-bar ${barClass}"><span style="width: ${percent}%;"></span></div>
                <p class="text-xs text-gray-400">${row.subLabel}</p>
            </div>
        `;
        })
        .join('');
}

function renderInsights(data) {
    const container = document.getElementById('report-insights');
    if (!container) return;

    container.innerHTML = `
        <div class="p-4 rounded-xl bg-[#F5F7FA] dark:bg-[#1A252F]">
            <p class="text-xs text-gray-500">أعلى مسار بالمحطات</p>
            <p class="text-lg font-bold text-[#2C3E50] dark:text-white">${data.maxStopsLabel}</p>
        </div>
        <div class="p-4 rounded-xl bg-[#F5F7FA] dark:bg-[#1A252F]">
            <p class="text-xs text-gray-500">أعلى مسار بالحافلات</p>
            <p class="text-lg font-bold text-[#2C3E50] dark:text-white">${data.maxBusesLabel}</p>
        </div>
        <div class="p-4 rounded-xl bg-[#F5F7FA] dark:bg-[#1A252F]">
            <p class="text-xs text-gray-500">مسارات بدون محطات</p>
            <p class="text-lg font-bold text-[#2C3E50] dark:text-white">${formatNumber(data.routesWithoutStops)}</p>
        </div>
    `;
}

function getStatusBadge(stopsCount, busCount, busesPerStop) {
    if (stopsCount === 0) {
        return { label: 'بدون محطات', cls: 'report-status-low' };
    }
    if (busCount === 0) {
        return { label: 'بدون باصات', cls: 'report-status-low' };
    }
    if (busesPerStop < 0.6) {
        return { label: 'تغطية منخفضة', cls: 'report-status-warn' };
    }
    return { label: 'تغطية جيدة', cls: 'report-status-good' };
}

function renderTable(rows) {
    const tableBody = document.getElementById('report-table-body');
    if (!tableBody) return;

    if (!rows.length) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="6" class="px-4 py-6 text-center text-gray-400">لا توجد بيانات للعرض.</td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = rows
        .map((row) => {
            const badge = getStatusBadge(row.stops_count, row.bus_count, row.buses_per_stop);
            return `
            <tr>
                <td class="px-4 py-3 text-right text-sm text-gray-500">${row.route_id}</td>
                <td class="px-4 py-3 text-right text-sm font-semibold text-[#2C3E50] dark:text-white">${row.route_name}</td>
                <td class="px-4 py-3 text-center text-sm text-gray-500">${formatNumber(row.stops_count)}</td>
                <td class="px-4 py-3 text-center text-sm text-gray-500">${formatNumber(row.bus_count)}</td>
                <td class="px-4 py-3 text-center text-sm text-gray-500">${formatDecimal(row.buses_per_stop)}</td>
                <td class="px-4 py-3 text-center">
                    <span class="report-status-badge ${badge.cls}">${badge.label}</span>
                </td>
            </tr>
        `;
        })
        .join('');
}

function renderDistanceTable(payload) {
    const tableBody = document.getElementById('report-distance-body');
    if (!tableBody) return;

    window.distanceReport = payload;

    const buses = payload && Array.isArray(payload.buses) ? payload.buses : [];
    setText('report-distance-total', formatKm(payload ? payload.total_distance_km : 0));
    setText('report-distance-count', formatNumber(buses.length));

    if (!buses.length) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="4" class="px-4 py-6 text-center text-gray-400">لا توجد بيانات للعرض.</td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = buses
        .map((row) => `
            <tr>
                <td class="px-4 py-3 text-right text-sm text-gray-500">${row.license_plate} (#${row.bus_id})</td>
                <td class="px-4 py-3 text-right text-sm font-semibold text-[#2C3E50] dark:text-white">${row.route_name || 'غير مرتبط'}</td>
                <td class="px-4 py-3 text-center text-sm text-gray-500">${formatDecimal(row.distance_km)}</td>
                <td class="px-4 py-3 text-center text-sm text-gray-500">${formatNumber(row.points)}</td>
            </tr>
        `)
        .join('');
}

function renderFrequencyTable(payload) {
    const tableBody = document.getElementById('report-frequency-body');
    if (!tableBody) return;

    window.frequencyReport = payload;

    const records = payload && Array.isArray(payload.records) ? payload.records : [];
    const averageHeadway = calculateAverageHeadway(records);

    setText('report-frequency-average', formatMinutes(averageHeadway));
    setText('report-frequency-count', formatNumber(records.length));

    if (!records.length) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="4" class="px-4 py-6 text-center text-gray-400">لا توجد بيانات للعرض.</td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = records
        .map((row) => `
            <tr>
                <td class="px-4 py-3 text-right text-sm text-gray-500">${row.route_name || 'بدون اسم'}</td>
                <td class="px-4 py-3 text-right text-sm font-semibold text-[#2C3E50] dark:text-white">${row.stop_name || '--'}</td>
                <td class="px-4 py-3 text-center text-sm text-gray-500">${formatMinutes(row.avg_headway_minutes)}</td>
                <td class="px-4 py-3 text-center text-sm text-gray-500">${formatNumber(row.arrivals)}</td>
            </tr>
        `)
        .join('');
}

function calculateAverageHeadway(records) {
    const headways = records
        .map((row) => row.avg_headway_minutes)
        .filter((value) => value !== null && value !== undefined);
    if (!headways.length) return null;
    return headways.reduce((sum, value) => sum + value, 0) / headways.length;
}

function exportCsv(rows) {
    if (!rows.length) return;
    const headers = ['route_id', 'route_name', 'stops_count', 'bus_count', 'buses_per_stop'];
    const lines = [headers.join(',')];

    rows.forEach((row) => {
        const line = [
            row.route_id,
            `"${String(row.route_name).replace(/"/g, '""')}"`,
            row.stops_count,
            row.bus_count,
            row.buses_per_stop.toFixed(2),
        ].join(',');
        lines.push(line);
    });

    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const date = new Date().toISOString().slice(0, 10);
    link.href = url;
    link.download = `reports_${date}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
}

function exportDistanceCsv(payload) {
    const rows = payload && Array.isArray(payload.buses) ? payload.buses : [];
    if (!rows.length) return;

    const headers = ['bus_id', 'license_plate', 'route_id', 'route_name', 'distance_km', 'points'];
    const lines = [headers.join(',')];

    rows.forEach((row) => {
        const line = [
            row.bus_id,
            `"${String(row.license_plate).replace(/"/g, '""')}"`,
            row.route_id || '',
            `"${String(row.route_name || '').replace(/"/g, '""')}"`,
            Number(row.distance_km || 0).toFixed(3),
            row.points || 0,
        ].join(',');
        lines.push(line);
    });

    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const date = new Date().toISOString().slice(0, 10);
    link.href = url;
    link.download = `bus_distance_${date}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
}

function exportFrequencyCsv(payload) {
    const rows = payload && Array.isArray(payload.records) ? payload.records : [];
    if (!rows.length) return;

    const headers = ['route_id', 'route_name', 'stop_id', 'stop_name', 'avg_headway_minutes', 'arrivals', 'intervals'];
    const lines = [headers.join(',')];

    rows.forEach((row) => {
        const line = [
            row.route_id,
            `"${String(row.route_name || '').replace(/"/g, '""')}"`,
            row.stop_id,
            `"${String(row.stop_name || '').replace(/"/g, '""')}"`,
            row.avg_headway_minutes === null || row.avg_headway_minutes === undefined
                ? ''
                : Number(row.avg_headway_minutes).toFixed(2),
            row.arrivals || 0,
            row.intervals || 0,
        ].join(',');
        lines.push(line);
    });

    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const date = new Date().toISOString().slice(0, 10);
    link.href = url;
    link.download = `stop_frequency_${date}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
}

async function fetchJson(url) {
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
    }
    return response.json();
}

async function loadReports() {
    hideError();
    setTableLoading('routes', true);

    const updatedAt = new Date();
    const locale = getLocale();
    setText('report-updated-at', updatedAt.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' }));

    try {
        const [metricsRaw, routesRaw, busesRaw] = await Promise.all([
            fetchJson('/api/dashboard-metrics/?no_cache=1'),
            fetchJson('/api/bus-lines/?no_cache=1'),
            fetchJson(`/api/buses/?limit=${REPORT_LIMITS.buses}&no_cache=1`),
        ]);

        const metrics = metricsRaw || {};
        const routes = toArray(routesRaw);
        const buses = toArray(busesRaw);

        const busCounts = new Map();
        let assignedBuses = 0;

        buses.forEach((bus) => {
            const routeId = Number(bus.bus_line_id);
            if (Number.isFinite(routeId)) {
                assignedBuses += 1;
                busCounts.set(routeId, (busCounts.get(routeId) || 0) + 1);
            }
        });

        const totalBuses = Number(metrics.total_buses || buses.length || 0);
        const totalRoutes = Number(metrics.total_routes || routes.length || 0);
        const totalStops = Number(metrics.total_stops || 0);
        const activeBuses = Number(metrics.active_buses || 0);

        const routeRows = routes.map((route) => {
            const stopsCount = Number(route.stops_count || (route.stops ? route.stops.length : 0)) || 0;
            const busCount = busCounts.get(Number(route.route_id)) || 0;
            const busesPerStop = stopsCount ? busCount / stopsCount : 0;
            return {
                route_id: route.route_id,
                route_name: route.route_name || 'بدون اسم',
                stops_count: stopsCount,
                bus_count: busCount,
                buses_per_stop: busesPerStop,
            };
        });

        const routesWithStops = routeRows.filter((row) => row.stops_count > 0).length;
        const routesWithoutStops = routeRows.filter((row) => row.stops_count === 0).length;
        const totalStopsComputed = routeRows.reduce((sum, row) => sum + row.stops_count, 0);
        const avgStops = routesWithStops ? totalStopsComputed / routesWithStops : 0;
        const unassignedBuses = Math.max(0, totalBuses - assignedBuses);
        const assignedRate = totalBuses ? (assignedBuses / totalBuses) * 100 : 0;

        const topByBuses = [...routeRows]
            .sort((a, b) => b.bus_count - a.bus_count)
            .slice(0, REPORT_LIMITS.topRoutes)
            .map((row) => ({
                ...row,
                unit: 'باص',
                subLabel: `محطات: ${formatNumber(row.stops_count)}`,
                bus_count: row.bus_count,
            }));

        const topByStops = [...routeRows]
            .sort((a, b) => b.stops_count - a.stops_count)
            .slice(0, REPORT_LIMITS.topRoutes)
            .map((row) => ({
                ...row,
                unit: 'محطة',
                subLabel: `باصات: ${formatNumber(row.bus_count)}`,
                stops_count: row.stops_count,
            }));

        const maxStopsRoute = topByStops[0];
        const maxBusesRoute = topByBuses[0];

        setText('hero-total-buses', formatNumber(totalBuses));
        setText('hero-allocation-rate', formatPercent(assignedRate));

        renderKPIs({
            totalBuses,
            assignedBuses,
            unassignedBuses,
            totalRoutes,
            routesWithStops,
            routesWithoutStops,
            avgStops,
            assignedRate,
            activeBuses,
        });

        renderTopRoutes(
            'report-top-routes',
            topByBuses.map((row) => ({
                ...row,
                value: row.bus_count,
            })),
            topByBuses[0] ? topByBuses[0].bus_count : 0,
            'bus_count',
            ''
        );

        renderTopRoutes(
            'report-top-stops',
            topByStops.map((row) => ({
                ...row,
                value: row.stops_count,
            })),
            topByStops[0] ? topByStops[0].stops_count : 0,
            'stops_count',
            'warn'
        );

        renderInsights({
            maxStopsLabel: maxStopsRoute
                ? `${maxStopsRoute.route_name} (${formatNumber(maxStopsRoute.stops_count)} محطة)`
                : 'غير متاح',
            maxBusesLabel: maxBusesRoute
                ? `${maxBusesRoute.route_name} (${formatNumber(maxBusesRoute.bus_count)} باص)`
                : 'غير متاح',
            routesWithoutStops,
        });

        window.reportData = routeRows;
        window.reportSummary = {
            totalStops: totalStops || totalStopsComputed,
            totalBuses,
            assignedBuses,
        };

        refreshRoutesSectionIfNeeded();
        setTableLoading('routes', false);
    } catch (error) {
        console.error('Failed to load reports:', error);
        showError('تعذر تحميل التقارير. الرجاء التأكد من اتصال الخادم.');
        setTableLoading('routes', false);
    }
}

async function loadDistanceReport(period) {
    const safePeriod = period || 'day';
    setTableLoading('distance', true);
    try {
        const payload = await fetchJson(`/api/reports/bus-distance/?period=${safePeriod}&no_cache=1`);
        renderDistanceTable(payload);
        syncPanelHeight('distance');
        setTableLoading('distance', false);
        return payload;
    } catch (error) {
        console.error('Failed to load distance report:', error);
        renderDistanceTable({ buses: [], total_distance_km: 0 });
        syncPanelHeight('distance');
        setTableLoading('distance', false);
        return null;
    }
}

async function loadStopFrequency(period) {
    const safePeriod = period || 'day';
    setTableLoading('frequency', true);
    try {
        const payload = await fetchJson(`/api/reports/stop-frequency/?period=${safePeriod}&limit=200&no_cache=1`);
        renderFrequencyTable(payload);
        syncPanelHeight('frequency');
        setTableLoading('frequency', false);
        return payload;
    } catch (error) {
        console.error('Failed to load stop frequency report:', error);
        renderFrequencyTable({ records: [] });
        syncPanelHeight('frequency');
        setTableLoading('frequency', false);
        return null;
    }
}

async function loadSummaryKpis() {
    const periods = ['day', 'week', 'month'];

    try {
        const [distancePayloads, frequencyPayloads] = await Promise.all([
            Promise.all(
                periods.map((period) =>
                    fetchJson(`/api/reports/bus-distance/?period=${period}&limit=2000&no_cache=1`)
                )
            ),
            Promise.all(
                periods.map((period) =>
                    fetchJson(`/api/reports/stop-frequency/?period=${period}&limit=2000&no_cache=1`)
                )
            ),
        ]);

        setText('report-kpi-distance-day', formatKm(distancePayloads[0]?.total_distance_km || 0));
        setText('report-kpi-distance-week', formatKm(distancePayloads[1]?.total_distance_km || 0));
        setText('report-kpi-distance-month', formatKm(distancePayloads[2]?.total_distance_km || 0));

        setText('report-kpi-headway-day', formatMinutes(calculateAverageHeadway(frequencyPayloads[0]?.records || [])));
        setText('report-kpi-headway-week', formatMinutes(calculateAverageHeadway(frequencyPayloads[1]?.records || [])));
        setText('report-kpi-headway-month', formatMinutes(calculateAverageHeadway(frequencyPayloads[2]?.records || [])));
    } catch (error) {
        console.error('Failed to load summary KPIs:', error);
        setText('report-kpi-distance-day', '--');
        setText('report-kpi-distance-week', '--');
        setText('report-kpi-distance-month', '--');
        setText('report-kpi-headway-day', '--');
        setText('report-kpi-headway-week', '--');
        setText('report-kpi-headway-month', '--');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    loadReports();
    loadSummaryKpis();

    setupLazyRoutesSection();
    setupLazySection('distance', loadDistanceReport, 'report-distance-period');
    setupLazySection('frequency', loadStopFrequency, 'report-frequency-period');

    const refreshBtn = document.getElementById('report-refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => {
            refreshBtn.disabled = true;
            refreshBtn.classList.add('opacity-70');
            Promise.all([
                loadReports(),
                loadSummaryKpis(),
                reportSectionState.distance.isOpen ? loadDistanceReport(getActivePeriod('report-distance-period')) : Promise.resolve(null),
                reportSectionState.frequency.isOpen ? loadStopFrequency(getActivePeriod('report-frequency-period')) : Promise.resolve(null),
            ]).finally(() => {
                refreshBtn.disabled = false;
                refreshBtn.classList.remove('opacity-70');
            });
        });
    }

    const exportBtn = document.getElementById('report-export-btn');
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            if (window.reportData) {
                exportCsv(window.reportData);
            }
        });
    }

    const distanceExportBtn = document.getElementById('report-distance-export-btn');
    if (distanceExportBtn) {
        distanceExportBtn.addEventListener('click', () => {
            if (window.distanceReport) {
                exportDistanceCsv(window.distanceReport);
            }
        });
    }

    const frequencyExportBtn = document.getElementById('report-frequency-export-btn');
    if (frequencyExportBtn) {
        frequencyExportBtn.addEventListener('click', () => {
            if (window.frequencyReport) {
                exportFrequencyCsv(window.frequencyReport);
            }
        });
    }
});
