/**
 * V-SlicerVoice frontend.
 *
 * Responsibilities:
 * - Connect to the backend WebSocket and reconnect automatically.
 * - Capture microphone audio via the MediaRecorder API.
 * - Send audio blobs to the server and render returned commands.
 * - Provide manual controls for quick testing.
 */

const WS_URL = "ws://localhost:8080/ws";

// DOM elements
const recordBtn = document.getElementById("record-btn");
const statusDiv = document.getElementById("status");
const transcriptDiv = document.getElementById("transcript");
const commandDiv = document.getElementById("command");
const ctImage = document.getElementById("ct-scan-image");
const sliceLabel = document.getElementById("slice-label");

// Viewer state
const state = {
    scale: 1.0,
    slice: 1,
    contrast: 1.0,
};

let socket = null;
let mediaRecorder = null;
let audioChunks = [];
let reconnectTimer = null;

// ---------------------------------------------------------------------------
// WebSocket
// ---------------------------------------------------------------------------
function connect() {
    if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
        return;
    }

    updateStatus("Đang kết nối đến AI Server...");
    socket = new WebSocket(WS_URL);

    socket.onopen = () => {
        updateStatus("Đã kết nối với AI Server.");
        recordBtn.disabled = false;
        clearTimeout(reconnectTimer);
    };

    socket.onclose = () => {
        updateStatus("Mất kết nối với Server. Đang thử kết nối lại...");
        recordBtn.disabled = true;
        scheduleReconnect();
    };

    socket.onerror = (err) => {
        console.error("WebSocket error:", err);
        updateStatus("Lỗi kết nối WebSocket.");
    };

    socket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleServerMessage(data);
    };
}

function scheduleReconnect() {
    clearTimeout(reconnectTimer);
    reconnectTimer = setTimeout(connect, 2000);
}

function updateStatus(message) {
    statusDiv.textContent = message;
}

// ---------------------------------------------------------------------------
// Command handling
// ---------------------------------------------------------------------------
function handleServerMessage(data) {
    const { transcript, command, error } = data;

    if (error) {
        updateStatus(`Lỗi: ${error}`);
        return;
    }

    transcriptDiv.textContent = transcript ? `Bạn nói: "${transcript}"` : "";
    commandDiv.textContent = command ? `Lệnh: ${JSON.stringify(command)}` : "";

    if (!command) return;

    switch (command.action) {
        case "zoom":
            applyZoom(command.value);
            updateStatus(`Thực thi: Zoom x${command.value}`);
            break;
        case "slice":
            applySlice(command.value);
            updateStatus(`Thực thi: Chuyển đến lát cắt ${command.value}`);
            break;
        case "contrast":
            applyContrast(command.value);
            updateStatus(`Thực thi: Điều chỉnh tương phản ${command.value}`);
            break;
        case "unknown":
            updateStatus("Không hiểu lệnh. Vui lòng thử lại.");
            break;
        default:
            updateStatus(`Hành động chưa hỗ trợ: ${command.action}`);
    }
}

function applyZoom(value) {
    const numericValue = parseFloat(value) || 1.0;
    state.scale = Math.max(0.2, Math.min(numericValue, 5.0));
    renderViewer();
}

function applySlice(value) {
    const numericValue = parseInt(value, 10) || 1;
    state.slice = Math.max(1, numericValue);
    // In a real DICOM viewer this would load a different slice image.
    // For the mock viewer we just update the label and add a subtle effect.
    renderViewer();
}

function applyContrast(value) {
    const numericValue = parseFloat(value) || 1.0;
    state.contrast = Math.max(0.2, Math.min(numericValue, 3.0));
    renderViewer();
}

function renderViewer() {
    ctImage.style.transform = `scale(${state.scale})`;
    ctImage.style.filter = `contrast(${state.contrast})`;
    sliceLabel.textContent = `Slice: ${state.slice}`;
}

function resetViewer() {
    state.scale = 1.0;
    state.slice = 1;
    state.contrast = 1.0;
    renderViewer();
    updateStatus("Đã đặt lại trạng thái.");
}

// ---------------------------------------------------------------------------
// Audio recording
// ---------------------------------------------------------------------------
async function initRecorder() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const mimeType = getSupportedMimeType();
        mediaRecorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = async () => {
            const blob = new Blob(audioChunks, { type: mediaRecorder.mimeType || "audio/webm" });
            audioChunks = [];
            updateStatus("Đang phân tích câu lệnh...");

            if (socket && socket.readyState === WebSocket.OPEN) {
                const buffer = await blob.arrayBuffer();
                socket.send(buffer);
            } else {
                updateStatus("Chưa kết nối được đến server.");
            }
        };

        recordBtn.disabled = false;
        updateStatus("Sẵn sàng. Nhấn giữ nút micro để nói.");
    } catch (err) {
        console.error("Microphone access error:", err);
        updateStatus("Không thể truy cập microphone. Vui lòng cấp quyền.");
        recordBtn.disabled = true;
    }
}

function getSupportedMimeType() {
    const candidates = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg;codecs=opus",
        "audio/mp4",
        "audio/wav",
    ];
    return candidates.find((type) => MediaRecorder.isTypeSupported(type)) || "";
}

function startRecording() {
    if (!mediaRecorder || mediaRecorder.state === "recording") return;
    audioChunks = [];
    mediaRecorder.start();
    recordBtn.classList.add("recording");
    recordBtn.textContent = "Đang ghi âm... Thả ra để gửi";
    updateStatus("Đang lắng nghe...");
}

function stopRecording() {
    if (!mediaRecorder || mediaRecorder.state !== "recording") return;
    mediaRecorder.stop();
    recordBtn.classList.remove("recording");
    recordBtn.textContent = "Nhấn giữ để nói (Push-to-Talk)";
}

// ---------------------------------------------------------------------------
// Event listeners
// ---------------------------------------------------------------------------
function bindEvents() {
    // Mouse push-to-talk
    recordBtn.addEventListener("mousedown", startRecording);
    recordBtn.addEventListener("mouseup", stopRecording);
    recordBtn.addEventListener("mouseleave", stopRecording);

    // Touch push-to-talk
    recordBtn.addEventListener("touchstart", (e) => {
        e.preventDefault();
        startRecording();
    });
    recordBtn.addEventListener("touchend", (e) => {
        e.preventDefault();
        stopRecording();
    });

    // Manual controls
    document.getElementById("zoom-in").addEventListener("click", () => applyZoom(state.scale + 0.2));
    document.getElementById("zoom-out").addEventListener("click", () => applyZoom(state.scale - 0.2));
    document.getElementById("reset").addEventListener("click", resetViewer);
}

// ---------------------------------------------------------------------------
// Bootstrap
// ---------------------------------------------------------------------------
function init() {
    bindEvents();
    connect();
    initRecorder();
}

init();
