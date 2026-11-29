// =========================================================
// BunkBuffer - Interactive Frontend Logic
// =========================================================

let currentSimMode = "subject"; // "subject" or "full_day"

document.addEventListener("DOMContentLoaded", () => {
    initCheckInToggles();
    initSimulator();
    initAIChat();
    startLiveClock();
});

// --- 0. LIVE CLOCK (SECONDS & AM/PM) ---
function startLiveClock() {
    const clockEl = document.getElementById("liveClockText");
    if (!clockEl) return;

    function update() {
        const now = new Date();
        let hours = now.getHours();
        const minutes = String(now.getMinutes()).padStart(2, '0');
        const seconds = String(now.getSeconds()).padStart(2, '0');
        const ampm = hours >= 12 ? 'PM' : 'AM';
        hours = hours % 12;
        hours = hours ? hours : 12; // 0 becomes 12
        const strTime = `${String(hours).padStart(2, '0')}:${minutes}:${seconds} ${ampm}`;
        clockEl.innerText = strTime;
    }
    update();
    setInterval(update, 1000);
}

// --- 1. DAILY EVENING CHECK-IN ---
function initCheckInToggles() {
    const classRows = document.querySelectorAll(".class-checkin-row");
    classRows.forEach(row => {
        const btns = row.querySelectorAll(".toggle-btn");
        btns.forEach(btn => {
            btn.addEventListener("click", () => {
                btns.forEach(b => b.classList.remove("active", "attended", "missed", "cancelled"));
                const status = btn.getAttribute("data-status");
                btn.classList.add("active", status);
                row.setAttribute("data-selected-status", status);
            });
        });
    });
}

async function submitDailyLog() {
    const classRows = document.querySelectorAll(".class-checkin-row");
    const classesData = [];

    classRows.forEach(row => {
        const sub = row.getAttribute("data-subject");
        const status = row.getAttribute("data-selected-status") || "attended";
        classesData.push({
            subject: sub,
            status: status
        });
    });

    const notes = document.getElementById("dailyNotesInput") ? document.getElementById("dailyNotesInput").value : "";
    const submitBtn = document.getElementById("submitCheckInBtn");

    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = `⏳ Saving...`;
    }

    try {
        const res = await fetch("/api/daily-checkin", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                classes: classesData,
                notes: notes
            })
        });
        const result = await res.json();
        if (res.ok && result.status === "success") {
            showNotification("✅ Today's attendance logged! Metrics updated.");
            setTimeout(() => {
                window.location.reload();
            }, 900);
        } else {
            alert(result.message || "Error saving attendance");
            if (submitBtn) submitBtn.disabled = false;
        }
    } catch (err) {
        console.error(err);
        alert("Failed to connect to server");
        if (submitBtn) submitBtn.disabled = false;
    }
}

// --- 2. ONBOARDING & ERP SYNC MODAL ---
function openOnboardingModal() {
    const modal = document.getElementById("onboardingModal");
    if (modal) modal.classList.remove("hidden");
}

function closeOnboardingModal() {
    const modal = document.getElementById("onboardingModal");
    if (modal) modal.classList.add("hidden");
}

function addSubjectRow() {
    const container = document.getElementById("subjectsInputContainer");
    const row = document.createElement("div");
    row.className = "subject-form-row";
    row.style.display = "flex";
    row.style.gap = "10px";
    row.style.marginBottom = "10px";
    row.style.alignItems = "center";
    row.innerHTML = `
        <input type="text" placeholder="Subject Name (e.g. Maths)" class="form-control sub-name-input" style="flex: 2.2;">
        <input type="number" placeholder="Attended" class="form-control sub-att-input" style="flex: 1;" min="0" value="20">
        <input type="number" placeholder="Total" class="form-control sub-tot-input" style="flex: 1;" min="1" value="24">
        <select class="form-control sub-type-input" style="flex: 1.5; font-size: 13px;">
            <option value="theory">📖 Theory (1 hr)</option>
            <option value="lab">🧪 Practical (2 hrs)</option>
        </select>
        <button type="button" class="btn-outline" style="border-radius: 8px; padding: 8px 12px; cursor: pointer; color: #DC2626;" onclick="this.parentElement.remove()">✕</button>
    `;
    container.appendChild(row);
}

async function submitOnboarding(event) {
    if (event) event.preventDefault();

    const studentName = document.getElementById("onboardStudentName").value;
    const collegeName = document.getElementById("onboardCollegeName").value;
    const minCriteria = document.getElementById("onboardMinCriteria").value;

    const rows = document.querySelectorAll(".subject-form-row");
    const subjects = {};

    rows.forEach(r => {
        const nameInput = r.querySelector(".sub-name-input");
        const attInput = r.querySelector(".sub-att-input");
        const totInput = r.querySelector(".sub-tot-input");
        const typeSelect = r.querySelector(".sub-type-input");

        if (nameInput && nameInput.value.trim()) {
            const isLab = typeSelect ? (typeSelect.value === "lab") : false;
            subjects[nameInput.value.trim()] = {
                attended: parseInt(attInput.value) || 0,
                total: parseInt(totInput.value) || 0,
                is_lab: isLab
            };
        }
    });

    if (Object.keys(subjects).length === 0) {
        alert("Please enter at least one subject!");
        return;
    }

    try {
        const payload = {
            student_name: studentName,
            college_name: collegeName,
            minimum_criteria: minCriteria,
            subjects: subjects
        };
        if (typeof loadedPresetData !== "undefined" && loadedPresetData) {
            if (loadedPresetData.timetable) payload.timetable = loadedPresetData.timetable;
            if (loadedPresetData.day_timings) payload.day_timings = loadedPresetData.day_timings;
            if (loadedPresetData.periods) payload.periods = loadedPresetData.periods;
        }

        const res = await fetch("/api/onboarding", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.status === "success") {
            closeOnboardingModal();
            window.location.reload();
        }
    } catch (e) {
        alert("Failed to save onboarding data");
    }
}

// --- 3. DUAL-MODE BUNK SIMULATOR ---
function switchSimMode(mode) {
    currentSimMode = mode;
    const btnSub = document.getElementById("simModeSubjectBtn");
    const btnDay = document.getElementById("simModeDayBtn");
    const formSub = document.getElementById("simSubjectForm");
    const formDay = document.getElementById("simDayForm");
    const resultBox = document.getElementById("simResultDisplay");

    if (resultBox) resultBox.style.display = "none";

    if (mode === "subject") {
        btnSub.classList.add("active", "attended");
        btnDay.classList.remove("active", "attended");
        formSub.style.display = "block";
        formDay.style.display = "none";
    } else {
        btnDay.classList.add("active", "attended");
        btnSub.classList.remove("active", "attended");
        formSub.style.display = "none";
        formDay.style.display = "block";
    }
}

function initSimulator() {
    const runBtn = document.getElementById("simRunBtn");
    if (!runBtn) return;

    runBtn.addEventListener("click", async () => {
        const subSelect = document.getElementById("simSubjectSelect");
        const missCount = document.getElementById("simMissCount");
        const daySelect = document.getElementById("simDaySelect");

        let payload = { mode: currentSimMode };

        if (currentSimMode === "subject") {
            payload.subject = subSelect.value;
            payload.miss_count = parseInt(missCount.value) || 1;
        } else {
            payload.day_name = daySelect.value;
        }

        runBtn.disabled = true;
        runBtn.innerHTML = `⏳ Simulating...`;

        try {
            const res = await fetch("/api/simulate-bunk", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            renderSimResult(data);
        } catch (err) {
            console.error(err);
        } finally {
            runBtn.disabled = false;
            runBtn.innerHTML = `<i class="fa-solid fa-wand-magic-sparkles"></i> Run Simulation`;
        }
    });
}

function renderSimResult(data) {
    const resultBox = document.getElementById("simResultDisplay");
    if (!resultBox) return;

    resultBox.style.display = "block";

    if (data.mode === "subject") {
        const curSub = data.current_subject;
        const simSub = data.simulated_subject;
        const curTot = data.current_overall;
        const simTot = data.simulated_overall;

        const targetSub = (curSub && curSub.target) || 80;
        const targetTot = (curTot && curTot.target) || 80;
        const subBreached = simSub.percentage < targetSub;
        const totBreached = simTot.percentage < targetTot;

        const bg = (subBreached || totBreached) ? "#FEE2E2" : "#ECFCCB";
        const color = (subBreached || totBreached) ? "#B91C1C" : "#3F6212";

        resultBox.innerHTML = `
            <div style="background: ${bg}; color: ${color}; border-radius: 12px; padding: 14px; margin-top: 14px; border: 1.5px solid ${color}33;">
                <div style="font-weight: 700; font-size: 15px; margin-bottom: 8px; display: flex; align-items: center; gap: 6px;">
                    ${(subBreached || totBreached) ? '⚠️ Warning: Threshold Alert!' : '✅ Safe Leave Predicted!'}
                </div>

                <!-- 1. Subject-Specific Impact -->
                <div style="background: white; border-radius: 8px; padding: 10px; margin-bottom: 8px; border: 1px solid #E7E0D6; color: #292524;">
                    <div style="font-weight: 700; font-size: 13.5px; margin-bottom: 2px;">
                        📚 ${data.subject} Impact ${data.is_lab ? '(🧪 Practical - 2 hrs weight)' : ''}
                    </div>
                    <div style="font-size: 13px;">
                        Current: <strong>${curSub.percentage}%</strong> ➔ After skipping: <strong>${simSub.percentage}%</strong> 
                        <span style="color: #DC2626; font-weight: 600;">(${data.subject_drop}%)</span>
                    </div>
                    <div style="font-size: 12px; color: ${simSub.status === 'Safe' ? '#3F6212' : '#DC2626'}; font-weight: 600; margin-top: 4px;">
                        ${simSub.message}
                    </div>
                </div>

                <!-- 2. Total College Attendance Impact -->
                <div style="background: white; border-radius: 8px; padding: 10px; border: 1px solid #E7E0D6; color: #292524;">
                    <div style="font-weight: 700; font-size: 13.5px; margin-bottom: 2px;">
                        🏛️ Total College Attendance Impact
                    </div>
                    <div style="font-size: 13px;">
                        Overall: <strong>${curTot.percentage}%</strong> ➔ After skipping: <strong>${simTot.percentage}%</strong> 
                        <span style="color: #DC2626; font-weight: 600;">(${data.overall_drop}%)</span>
                    </div>
                    <div style="font-size: 12px; color: ${simTot.status === 'Safe' ? '#3F6212' : '#DC2626'}; font-weight: 600; margin-top: 4px;">
                        ${simTot.message}
                    </div>
                </div>
            </div>
        `;
    } else {
        // Full day mode
        const curTot = data.current_overall;
        const simTot = data.simulated_overall;
        const bg = data.will_breach_overall ? "#FEE2E2" : "#ECFCCB";
        const color = data.will_breach_overall ? "#B91C1C" : "#3F6212";

        let subjectsHtml = data.subjects_impact.map(s => `
            <div style="display: flex; justify-content: space-between; font-size: 12px; padding: 4px 0; border-bottom: 1px dashed #E7E0D6;">
                <span><strong>${s.subject}</strong> (${s.periods_missed} period${s.periods_missed > 1 ? 's' : ''})</span>
                <span>${s.old_pct}% ➔ <strong style="color: ${s.status === 'Safe' ? '#3F6212' : '#DC2626'};">${s.new_pct}%</strong></span>
            </div>
        `).join("");

        resultBox.innerHTML = `
            <div style="background: ${bg}; color: ${color}; border-radius: 12px; padding: 14px; margin-top: 14px; border: 1.5px solid ${color}33;">
                <div style="font-weight: 700; font-size: 15px; margin-bottom: 6px;">
                    ${data.will_breach_overall ? '🚨 Critical: Bunking ' + data.day_name + ' breaches ' + (data.target || 80) + '%!' : '✅ Bunking ' + data.day_name + ' is within buffer!'}
                </div>
                <div style="font-size: 13px; margin-bottom: 8px;">
                    Total Periods Missed on ${data.day_name}: <strong>${data.total_periods_missed} Periods</strong>
                </div>

                <!-- Total Overall Impact -->
                <div style="background: white; border-radius: 8px; padding: 10px; margin-bottom: 8px; border: 1px solid #E7E0D6; color: #292524;">
                    <div style="font-weight: 700; font-size: 13.5px; margin-bottom: 2px;">
                        🏛️ Total College Attendance Percentage
                    </div>
                    <div style="font-size: 13px;">
                        Current: <strong>${curTot.percentage}%</strong> ➔ After missing whole day: <strong>${simTot.percentage}%</strong>
                        <span style="color: #DC2626; font-weight: 600;">(${data.overall_drop}%)</span>
                    </div>
                </div>

                <!-- Subject-wise drops -->
                <div style="background: white; border-radius: 8px; padding: 10px; border: 1px solid #E7E0D6; color: #292524;">
                    <div style="font-weight: 700; font-size: 13px; margin-bottom: 6px;">
                        Breakdown of Affected Subjects on ${data.day_name}:
                    </div>
                    ${subjectsHtml}
                </div>
            </div>
        `;
    }
}

// --- 4. TIMETABLE CUSTOMIZATION MODAL ---
function openTimetableModal() {
    const modal = document.getElementById("timetableModal");
    if (modal) modal.classList.remove("hidden");
}

function closeTimetableModal() {
    const modal = document.getElementById("timetableModal");
    if (modal) modal.classList.add("hidden");
}

async function saveCustomTimetable() {
    const table = document.getElementById("editableTimetableGrid");
    if (!table) return;

    // Read period timing headers
    const headerInputs = table.querySelectorAll(".edit-period-header-input");
    const newPeriods = [];
    headerInputs.forEach(inp => {
        newPeriods.push(inp.value.trim() || "Period");
    });

    // Read day timing inputs (e.g. Wednesday 08:30 - 03:30)
    const dayTimingInputs = table.querySelectorAll(".edit-day-timing-input");
    const newDayTimings = {};
    dayTimingInputs.forEach(inp => {
        const dayKey = inp.getAttribute("data-day");
        newDayTimings[dayKey] = inp.value.trim() || "08:30 AM - 12:45 PM";
    });

    // Read slot dropdown selections
    const rows = table.querySelectorAll("tbody tr");
    const newTimetable = [];

    rows.forEach(tr => {
        const rowSlots = [];
        const selects = tr.querySelectorAll(".edit-slot-select");
        selects.forEach(sel => {
            rowSlots.push(sel.value || "Free Slot");
        });
        newTimetable.push(rowSlots);
    });

    try {
        const res = await fetch("/api/update-timetable", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ 
                timetable: newTimetable,
                periods: newPeriods,
                day_timings: newDayTimings
            })
        });
        const data = await res.json();
        if (data.status === "success") {
            closeTimetableModal();
            showNotification("✅ Timetable, periods, and daily hours updated successfully!");
            setTimeout(() => window.location.reload(), 700);
        } else {
            alert("Error updating timetable: " + data.message);
        }
    } catch (e) {
        alert("Failed to communicate with server");
    }
}

function applyPresetTimings(preset) {
    const table = document.getElementById("editableTimetableGrid");
    if (!table) return;

    const presetTimings = [
        "Period 1\n08:30-09:30",
        "Period 2\n09:30-10:30",
        "Tea Break\n10:30-10:45",
        "Period 3\n10:45-11:45",
        "Period 4\n11:45-12:45",
        "Lunch Break\n12:45-01:30",
        "Period 5 (Lab)\n01:30-02:30",
        "Period 6 (Lab)\n02:30-03:30"
    ];

    const headerInputs = table.querySelectorAll(".edit-period-header-input");
    headerInputs.forEach((inp, idx) => {
        if (idx < presetTimings.length) {
            inp.value = presetTimings[idx];
        }
    });

    const dayTimingInputs = table.querySelectorAll(".edit-day-timing-input");
    dayTimingInputs.forEach(inp => {
        const day = inp.getAttribute("data-day");
        if (day === "Wednesday") {
            inp.value = "08:30 AM - 03:30 PM";
        } else {
            inp.value = "08:30 AM - 12:45 PM";
        }
    });

    // Auto-select Tea Break for 3rd column (index 2) across all days
    const rows = table.querySelectorAll("tbody tr");
    rows.forEach((tr, dayIdx) => {
        const selects = tr.querySelectorAll(".edit-slot-select");
        if (selects.length > 2) {
            selects[2].value = "Tea Break";
        }
        // If not Wednesday (dayIdx != 2), mark afternoon slots as Class Dismissed
        if (dayIdx !== 2) {
            for (let s = 5; s < selects.length; s++) {
                selects[s].value = "Class Dismissed";
            }
        } else {
            if (selects.length > 5) selects[5].value = "Lunch Break";
        }
    });

    showNotification("⏰ Preset applied: Wednesday runs till 03:30 PM, other days till 12:45 PM!");
}

// --- 5. AI STUDY MENTOR CHAT ---
function initAIChat() {
    const sendBtn = document.getElementById("aiSendBtn");
    const inputField = document.getElementById("aiChatInput");

    if (sendBtn && inputField) {
        sendBtn.addEventListener("click", () => sendAIMessage());
        inputField.addEventListener("keydown", (e) => {
            if (e.key === "Enter") sendAIMessage();
        });
    }
}

function askSuggestedQuery(text) {
    const inputField = document.getElementById("aiChatInput");
    if (inputField) {
        inputField.value = text;
        sendAIMessage();
    }
}

async function sendAIMessage() {
    const inputField = document.getElementById("aiChatInput");
    const history = document.getElementById("aiChatHistory");
    if (!inputField || !history) return;

    const query = inputField.value.trim();
    if (!query) return;

    const userBubble = document.createElement("div");
    userBubble.className = "chat-bubble user";
    userBubble.innerText = query;
    history.appendChild(userBubble);
    inputField.value = "";
    history.scrollTop = history.scrollHeight;

    const loadingBubble = document.createElement("div");
    loadingBubble.className = "chat-bubble ai";
    loadingBubble.innerHTML = `<em>Thinking & pulling engineering concepts...</em>`;
    history.appendChild(loadingBubble);
    history.scrollTop = history.scrollHeight;

    try {
        const res = await fetch("/api/ask-ai", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: query })
        });
        const data = await res.json();
        loadingBubble.innerHTML = parseSimpleMarkdown(data.answer);
        history.scrollTop = history.scrollHeight;
    } catch (err) {
        loadingBubble.innerHTML = `⚠️ Failed to get answer. Please check if server is running.`;
    }
}

function parseSimpleMarkdown(md) {
    if (!md) return "";
    let html = md
        .replace(/### (.*?)\n/g, '<h4 style="margin: 8px 0 4px; font-size: 15px; font-weight: 700; color: #B45309;">$1</h4>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/```python([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
        .replace(/```java([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
        .replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\n\n/g, '<br/><br/>')
        .replace(/\n/g, '<br/>');
    return html;
}

// --- 6. TOAST NOTIFICATION ---
function showNotification(msg) {
    const toast = document.createElement("div");
    toast.innerText = msg;
    toast.style.position = "fixed";
    toast.style.bottom = "24px";
    toast.style.right = "24px";
    toast.style.background = "#292524";
    toast.style.color = "#FAF7F2";
    toast.style.padding = "14px 22px";
    toast.style.borderRadius = "12px";
    toast.style.boxShadow = "0 10px 25px rgba(0,0,0,0.2)";
    toast.style.zIndex = "9999";
    toast.style.fontWeight = "600";
    toast.style.fontSize = "14px";
    toast.style.transition = "all 0.3s ease";
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        setTimeout(() => toast.remove(), 300);
    }, 2800);
}

// --- 7. WHATSAPP & LINK SHARING ---
function openShareModal() {
    const modal = document.getElementById("shareModal");
    if (modal) {
        modal.classList.remove("hidden");
        const publicInput = document.getElementById("sharePublicInput");
        if (publicInput && window.location.origin) {
            publicInput.value = window.location.origin;
        }
    }
}

function closeShareModal() {
    const modal = document.getElementById("shareModal");
    if (modal) modal.classList.add("hidden");
}

function copyShareLink(inputId) {
    const input = document.getElementById(inputId);
    if (!input) return;
    input.select();
    input.setSelectionRange(0, 99999); // mobile support
    navigator.clipboard.writeText(input.value).then(() => {
        showNotification("📋 Link copied to clipboard!");
    }).catch(() => {
        document.execCommand("copy");
        showNotification("📋 Link copied to clipboard!");
    });
}

function launchWhatsAppDirect() {
    const linkInput = document.getElementById("sharePublicInput");
    const link = linkInput ? linkInput.value : window.location.href;
    const msg = `Hey! Check out *BunkBuffer* 🎓 - Smart Attendance Safety Buffer & 2D Timetable Optimizer for MIT-WPU CSE Core:\n${link}`;
    const whatsappUrl = `https://api.whatsapp.com/send?text=${encodeURIComponent(msg)}`;
    window.open(whatsappUrl, "_blank");
}

// --- 8. MULTI-PROFILE & TIMETABLE PRESETS ---
let loadedPresetData = null;

function toggleProfileMenu(e) {
    if (e) {
        e.preventDefault();
        e.stopPropagation();
    }
    const dropdown = document.getElementById("profileDropdown");
    if (!dropdown) return;
    const isHidden = dropdown.classList.contains("hidden") || dropdown.style.display === "none";
    if (isHidden) {
        dropdown.classList.remove("hidden");
        dropdown.style.display = "block";
    } else {
        dropdown.classList.add("hidden");
        dropdown.style.display = "none";
    }
}

function closeProfileMenu() {
    const dropdown = document.getElementById("profileDropdown");
    if (dropdown) {
        dropdown.classList.add("hidden");
        dropdown.style.display = "none";
    }
}

function handleProfileRowClick(profileId, isActive, e) {
    if (e && e.target && e.target.closest("button")) {
        // Delete button was clicked, don't switch/close
        return;
    }
    closeProfileMenu();
    if (!isActive && profileId) {
        window.location.href = `/switch-profile/${profileId}`;
    }
}

document.addEventListener("click", (e) => {
    const dropdown = document.getElementById("profileDropdown");
    const chipBtn = document.getElementById("profileChipBtn");
    if (dropdown && dropdown.style.display !== "none" && !dropdown.classList.contains("hidden")) {
        if (!dropdown.contains(e.target) && (!chipBtn || !chipBtn.contains(e.target))) {
            closeProfileMenu();
        }
    }
});

document.addEventListener("touchstart", (e) => {
    const dropdown = document.getElementById("profileDropdown");
    const chipBtn = document.getElementById("profileChipBtn");
    if (dropdown && dropdown.style.display !== "none" && !dropdown.classList.contains("hidden")) {
        if (!dropdown.contains(e.target) && (!chipBtn || !chipBtn.contains(e.target))) {
            closeProfileMenu();
        }
    }
}, { passive: true });

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        closeProfileMenu();
    }
});

function openAddProfileModal() {
    const modal = document.getElementById("addProfileModal");
    if (modal) {
        modal.classList.remove("hidden");
        const nameInput = document.getElementById("newProfileName");
        if (nameInput) {
            nameInput.value = "";
            nameInput.focus();
        }
    }
}

function closeAddProfileModal() {
    const modal = document.getElementById("addProfileModal");
    if (modal) modal.classList.add("hidden");
}

async function submitNewProfile(e) {
    if (e) e.preventDefault();
    const name = document.getElementById("newProfileName").value.trim();
    if (!name) {
        alert("Please enter a student name!");
        return;
    }
    const college = document.getElementById("newProfileCollege").value.trim();
    const criteria = parseInt(document.getElementById("newProfileCriteria").value) || 80;
    
    let timetableSource = "aarya";
    const radios = document.getElementsByName("timetableSource");
    for (const r of radios) {
        if (r.checked) {
            timetableSource = r.value;
            break;
        }
    }

    try {
        const res = await fetch("/api/add-profile", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                name: name,
                college: college,
                criteria: criteria,
                timetable_source: timetableSource
            })
        });
        const data = await res.json();
        if (data.status === "success") {
            closeAddProfileModal();
            showNotification(`✨ Welcome ${name}! Switched to your new profile.`);
            setTimeout(() => {
                window.location.href = "/";
            }, 400);
        } else {
            alert(data.message || "Failed to create profile");
        }
    } catch (err) {
        alert("Error creating profile: " + err.message);
    }
}

async function confirmDeleteProfile(profileId, profileName, event) {
    if (event) {
        event.stopPropagation();
        event.preventDefault();
    }
    
    if (profileId === 'aarya') {
        alert("The primary default profile 'Aarya' cannot be deleted.");
        return;
    }

    const confirmed = confirm(`Are you sure you want to permanently delete the profile for "${profileName}"?\n\nThis will remove all their attendance records and timetable data.`);
    if (!confirmed) return;

    try {
        const res = await fetch(`/api/delete-profile/${profileId}`, {
            method: "POST"
        });
        const data = await res.json();
        if (data.status === "success") {
            showNotification(`🗑️ Profile for "${profileName}" removed.`);
            setTimeout(() => {
                window.location.href = data.redirect || "/";
            }, 400);
        } else {
            alert(data.message || "Failed to remove profile.");
        }
    } catch (err) {
        alert("Error removing profile: " + err.message);
    }
}

async function loadMitwpuPresetIntoForm() {
    try {
        const res = await fetch("/api/preset-mitwpu");
        const preset = await res.json();
        loadedPresetData = preset;

        const collegeInput = document.getElementById("onboardCollegeName");
        if (collegeInput) collegeInput.value = preset.college_name || "MIT-WPU (B.Tech CSE Core - Div 5)";

        const criteriaInput = document.getElementById("onboardMinCriteria");
        if (criteriaInput) criteriaInput.value = preset.minimum_criteria || 80;

        const container = document.getElementById("subjectsInputContainer");
        if (container && preset.subjects) {
            container.innerHTML = "";
            for (const [sub, info] of Object.entries(preset.subjects)) {
                const row = document.createElement("div");
                row.className = "subject-form-row";
                row.style.display = "flex";
                row.style.gap = "10px";
                row.style.marginBottom = "10px";
                row.style.alignItems = "center";
                row.innerHTML = `
                    <input type="text" value="${sub}" placeholder="Subject Name" class="form-control sub-name-input" style="flex: 2.2;" required>
                    <input type="number" value="${info.attended}" placeholder="Attended" class="form-control sub-att-input" style="flex: 1;" min="0" required>
                    <input type="number" value="${info.total}" placeholder="Total" class="form-control sub-tot-input" style="flex: 1;" min="1" required>
                    <select class="form-control sub-type-input" style="flex: 1.5; font-size: 13px;">
                        <option value="theory" ${!info.is_lab ? 'selected' : ''}>📖 Theory (1 hr)</option>
                        <option value="lab" ${info.is_lab ? 'selected' : ''}>🧪 Practical (2 hrs)</option>
                    </select>
                    <button type="button" class="btn-outline" style="border-radius: 8px; padding: 8px 12px; cursor: pointer; color: #DC2626;" onclick="this.parentElement.remove()">✕</button>
                `;
                container.appendChild(row);
            }
        }
        showNotification("⚡ Loaded MIT-WPU Division 5 timetable & subjects! Now enter your ERP numbers.");
    } catch (err) {
        showNotification("⚠️ Could not load preset: " + err.message);
    }
}

function clearOnboardingSubjects() {
    const container = document.getElementById("subjectsInputContainer");
    if (container) {
        container.innerHTML = "";
        addSubjectRow();
    }
    showNotification("🧹 Cleared subjects. You can add your custom subjects now.");
}
