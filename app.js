const API_BASE = '/api';

let members = [];
let trainings = [];
let races = [];

function getPositionBadge(position) {
    const map = { '鼓手': 'drummer', '舵手': 'helmsman', '桡手': 'rower' };
    return `<span class="badge badge-${map[position] || ''}">${position}</span>`;
}

function getIntensityBadge(intensity) {
    const map = { '轻松': 'easy', '中等': 'medium', '高强度': 'hard' };
    return `<span class="badge badge-${map[intensity] || ''}">${intensity}</span>`;
}

function getAwardBadge(award) {
    const map = { '冠军': 'champion', '亚军': 'runnerup', '季军': 'third', '参与': 'participate' };
    return `<span class="badge badge-${map[award] || ''}">${award}</span>`;
}

async function request(url, method, data) {
    const options = { method, headers: { 'Content-Type': 'application/json' } };
    if (data) options.body = JSON.stringify(data);
    const res = await fetch(url, options);
    const result = await res.json();
    if (!res.ok) throw new Error(result.error || '请求失败');
    return result;
}

function initTabs() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            btn.classList.add('active');
            document.getElementById(btn.dataset.tab).classList.add('active');
            if (btn.dataset.tab === 'statistics') {
                loadAttendanceSelect();
                loadTopAttendance();
            }
        });
    });
}

async function loadMembers() {
    try {
        members = await request(`${API_BASE}/members`, 'GET');
        renderMembers();
        renderAttendeeCheckboxes();
    } catch (e) {
        alert('加载队员失败: ' + e.message);
    }
}

function renderMembers() {
    const container = document.getElementById('members-list');
    if (members.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div style="font-size: 3rem;">👥</div>
                <p>暂无队员，请先添加队员</p>
            </div>`;
        return;
    }
    let html = `<table><thead><tr>
        <th>昵称</th><th>位置</th><th>加入日期</th><th>联系方式</th><th>操作</th>
    </tr></thead><tbody>`;
    members.forEach(m => {
        html += `<tr>
            <td><strong>${m.nickname}</strong></td>
            <td>${getPositionBadge(m.position)}</td>
            <td>${m.join_date}</td>
            <td>${m.contact || '-'}</td>
            <td class="actions">
                <button class="btn btn-secondary" onclick="editMember(${m.id})">编辑</button>
                <button class="btn btn-danger" onclick="deleteMember(${m.id})">删除</button>
            </td>
        </tr>`;
    });
    html += `</tbody></table>`;
    container.innerHTML = html;
}

async function addMember() {
    const nickname = document.getElementById('member-nickname').value.trim();
    const position = document.getElementById('member-position').value;
    const join_date = document.getElementById('member-join-date').value;
    const contact = document.getElementById('member-contact').value.trim();

    if (!nickname || !join_date) {
        alert('请填写必填项');
        return;
    }
    try {
        await request(`${API_BASE}/members`, 'POST', { nickname, position, join_date, contact });
        document.getElementById('member-nickname').value = '';
        document.getElementById('member-contact').value = '';
        document.getElementById('member-join-date').value = '';
        await loadMembers();
    } catch (e) {
        alert('添加失败: ' + e.message);
    }
}

async function editMember(id) {
    const member = members.find(m => m.id === id);
    if (!member) return;

    const nickname = prompt('修改昵称：', member.nickname);
    if (nickname === null) return;
    if (!nickname.trim()) {
        alert('昵称不能为空');
        return;
    }

    const positions = ['鼓手', '舵手', '桡手'];
    let position = prompt(`修改位置（鼓手/舵手/桡手）：`, member.position);
    if (position === null) return;
    position = position.trim();
    if (!positions.includes(position)) {
        alert('位置必须是：鼓手、舵手或桡手');
        return;
    }

    let join_date = prompt('修改加入日期（YYYY-MM-DD）：', member.join_date);
    if (join_date === null) return;
    join_date = join_date.trim();
    if (!/^\d{4}-\d{2}-\d{2}$/.test(join_date)) {
        alert('日期格式不正确');
        return;
    }

    let contact = prompt('修改联系方式：', member.contact || '');
    if (contact === null) return;

    try {
        await request(`${API_BASE}/members/${id}`, 'PUT', {
            nickname: nickname.trim(), position, join_date, contact: contact.trim()
        });
        await loadMembers();
    } catch (e) {
        alert('修改失败: ' + e.message);
    }
}

async function deleteMember(id) {
    const member = members.find(m => m.id === id);
    if (!member) return;
    if (!confirm(`确定要删除队员「${member.nickname}」吗？相关训练出勤记录也会被删除。`)) return;
    try {
        await request(`${API_BASE}/members/${id}`, 'DELETE');
        await loadMembers();
        await loadTrainings();
    } catch (e) {
        alert('删除失败: ' + e.message);
    }
}

function renderAttendeeCheckboxes() {
    const container = document.getElementById('attendee-checkboxes');
    if (members.length === 0) {
        container.innerHTML = '<p style="color: #94a3b8;">请先添加队员</p>';
        return;
    }
    container.innerHTML = members.map(m => `
        <div class="checkbox-item">
            <input type="checkbox" id="attendee-${m.id}" value="${m.id}">
            <label for="attendee-${m.id}">${m.nickname} (${m.position})</label>
        </div>
    `).join('');
}

async function loadTrainings() {
    try {
        trainings = await request(`${API_BASE}/trainings`, 'GET');
        renderTrainings();
    } catch (e) {
        alert('加载训练记录失败: ' + e.message);
    }
}

function renderTrainings() {
    const container = document.getElementById('trainings-list');
    if (trainings.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div style="font-size: 3rem;">📝</div>
                <p>暂无训练记录</p>
            </div>`;
        return;
    }
    let html = `<table><thead><tr>
        <th>日期</th><th>时长</th><th>强度</th><th>出席队员</th><th>操作</th>
    </tr></thead><tbody>`;
    trainings.forEach(t => {
        const attendeeTags = t.attendees.map(a =>
            `<span class="attendee-tag">${a.nickname}</span>`
        ).join('');
        html += `<tr>
            <td>${t.date}</td>
            <td>${t.duration} 小时</td>
            <td>${getIntensityBadge(t.intensity)}</td>
            <td>
                <div style="color: #64748b; font-size: 0.85rem;">${t.attendees.length} 人出席</div>
                <div class="attendee-tags">${attendeeTags}</div>
            </td>
            <td class="actions">
                <button class="btn btn-danger" onclick="deleteTraining(${t.id})">删除</button>
            </td>
        </tr>`;
    });
    html += `</tbody></table>`;
    container.innerHTML = html;
}

async function addTraining() {
    const date = document.getElementById('training-date').value;
    const duration = parseFloat(document.getElementById('training-duration').value);
    const intensity = document.getElementById('training-intensity').value;
    const checkboxes = document.querySelectorAll('#attendee-checkboxes input:checked');
    const attendees = Array.from(checkboxes).map(cb => parseInt(cb.value));

    if (!date || !duration || attendees.length === 0) {
        alert('请填写日期、时长，并勾选至少一位出席队员');
        return;
    }
    if (duration <= 0) {
        alert('训练时长必须是正数');
        return;
    }
    try {
        await request(`${API_BASE}/trainings`, 'POST', { date, duration, intensity, attendees });
        document.getElementById('training-date').value = '';
        document.querySelectorAll('#attendee-checkboxes input').forEach(cb => cb.checked = false);
        await loadTrainings();
    } catch (e) {
        alert('记录失败: ' + e.message);
    }
}

async function deleteTraining(id) {
    if (!confirm('确定要删除这条训练记录吗？')) return;
    try {
        await request(`${API_BASE}/trainings/${id}`, 'DELETE');
        await loadTrainings();
    } catch (e) {
        alert('删除失败: ' + e.message);
    }
}

async function loadRaces() {
    try {
        races = await request(`${API_BASE}/races`, 'GET');
        renderRaces();
    } catch (e) {
        alert('加载比赛记录失败: ' + e.message);
    }
}

function renderRaces() {
    const container = document.getElementById('races-list');
    if (races.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div style="font-size: 3rem;">🏆</div>
                <p>暂无比赛记录</p>
            </div>`;
        return;
    }
    let html = `<table><thead><tr>
        <th>赛事名称</th><th>日期</th><th>距离</th><th>成绩</th><th>获奖</th><th>操作</th>
    </tr></thead><tbody>`;
    races.forEach(r => {
        const minutes = Math.floor(r.result_seconds / 60);
        const seconds = (r.result_seconds % 60).toFixed(2);
        const timeStr = minutes > 0 ? `${minutes}分${seconds}秒` : `${seconds}秒`;
        html += `<tr>
            <td><strong>${r.event_name}</strong></td>
            <td>${r.date}</td>
            <td>${r.distance}</td>
            <td>${timeStr} <span style="color:#94a3b8; font-size:0.8rem;">(${r.result_seconds}s)</span></td>
            <td>${getAwardBadge(r.award)}</td>
            <td class="actions">
                <button class="btn btn-danger" onclick="deleteRace(${r.id})">删除</button>
            </td>
        </tr>`;
    });
    html += `</tbody></table>`;
    container.innerHTML = html;
}

async function addRace() {
    const event_name = document.getElementById('race-event').value.trim();
    const date = document.getElementById('race-date').value;
    const distance = document.getElementById('race-distance').value;
    const result_seconds = parseFloat(document.getElementById('race-result').value);
    const award = document.getElementById('race-award').value;

    if (!event_name || !date || !result_seconds) {
        alert('请填写所有必填项');
        return;
    }
    try {
        await request(`${API_BASE}/races`, 'POST', { event_name, date, distance, result_seconds, award });
        document.getElementById('race-event').value = '';
        document.getElementById('race-date').value = '';
        document.getElementById('race-result').value = '';
        await loadRaces();
    } catch (e) {
        alert('记录失败: ' + e.message);
    }
}

async function deleteRace(id) {
    if (!confirm('确定要删除这条比赛记录吗？')) return;
    try {
        await request(`${API_BASE}/races/${id}`, 'DELETE');
        await loadRaces();
    } catch (e) {
        alert('删除失败: ' + e.message);
    }
}

function loadAttendanceSelect() {
    const select = document.getElementById('attendance-member-select');
    select.innerHTML = '<option value="">选择队员...</option>' +
        members.map(m => `<option value="${m.id}">${m.nickname} (${m.position})</option>`).join('');
}

async function queryAttendance() {
    const memberId = document.getElementById('attendance-member-select').value;
    if (!memberId) {
        alert('请选择队员');
        return;
    }
    try {
        const data = await request(`${API_BASE}/statistics/attendance/${memberId}`, 'GET');
        const container = document.getElementById('attendance-result');
        if (data.message) {
            container.innerHTML = `
                <div style="text-align: center; padding: 2rem 0; color: #94a3b8;">
                    <div style="font-size: 2.5rem;">📝</div>
                    <p style="margin-top: 0.5rem; font-weight: 500;">${data.message}</p>
                    <p style="font-size: 0.85rem; margin-top: 0.3rem;">请先添加训练记录</p>
                </div>
            `;
            return;
        }
        container.innerHTML = `
            <div class="stat-item">
                <span class="stat-name">队员</span>
                <span style="font-weight: 600;">${data.nickname}</span>
            </div>
            <div class="stat-item">
                <span class="stat-name">总训练次数</span>
                <span>${data.total_trainings}</span>
            </div>
            <div class="stat-item">
                <span class="stat-name">签到次数</span>
                <span>${data.attended}</span>
            </div>
            <div class="stat-item">
                <span class="stat-name">出勤率</span>
                <span class="stat-value">${data.attendance_rate}%</span>
            </div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: ${data.attendance_rate}%;"></div>
            </div>
        `;
    } catch (e) {
        alert('查询失败: ' + e.message);
    }
}

async function loadTopAttendance() {
    try {
        const data = await request(`${API_BASE}/statistics/top-attendance`, 'GET');
        const container = document.getElementById('top-attendance');
        if (data.top_members.length === 0 || data.total_in_quarter === 0) {
            container.innerHTML = `
                <div style="text-align: center; color: #94a3b8; padding: 1.5rem 0;">
                    <p>本季度暂无训练记录</p>
                    <p style="font-size: 0.85rem; margin-top: 0.3rem;">统计从 ${data.quarter_start} 开始</p>
                </div>`;
            return;
        }
        let html = `<p style="font-size: 0.85rem; color: #64748b; margin-bottom: 1rem;">
            本季度从 ${data.quarter_start} 开始，共 ${data.total_in_quarter} 次训练
        </p>`;
        data.top_members.forEach((m, index) => {
            html += `
                <div class="stat-item">
                    <div style="flex: 1;">
                        <span class="rank rank-${index + 1}">${index + 1}</span>
                        <span class="stat-name">${m.nickname}</span>
                    </div>
                    <div style="text-align: right;">
                        <div style="font-weight: 600;">${m.attendance_rate}%</div>
                        <div style="font-size: 0.75rem; color: #94a3b8;">${m.attended}/${m.total_in_quarter} 次</div>
                    </div>
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${m.attendance_rate}%;"></div>
                </div>
            `;
        });
        container.innerHTML = html;
    } catch (e) {
        alert('加载排名失败: ' + e.message);
    }
}

async function init() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('member-join-date').value = today;
    document.getElementById('training-date').value = today;
    document.getElementById('race-date').value = today;

    initTabs();
    await loadMembers();
    await loadTrainings();
    await loadRaces();
}

document.addEventListener('DOMContentLoaded', init);
