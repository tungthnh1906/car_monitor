
// dashboard.js

const carImages = {
    CAR001: "https://images.unsplash.com/photo-1592198084033-aade902d1aae?w=1200",
    CAR002: "https://images.unsplash.com/photo-1544829099-b9a0c07fad1a?w=1200",
    CAR003: "https://images.unsplash.com/photo-1618843479313-40f8afb4b4d8?w=1200",
    CAR004: "https://images.unsplash.com/photo-1503376780353-7e6692767b70?w=1200"
};

const carNames = {
    CAR001: "Ferrari 488 GTB",
    CAR002: "Lamborghini Huracán",
    CAR003: "Mercedes-AMG GT",
    CAR004: "Porsche 911"
};

const carBrands = {
    CAR001: "FERRARI",
    CAR002: "LAMBORGHINI",
    CAR003: "MERCEDES",
    CAR004: "PORSCHE"
};

let selectedCar = "CAR001";
let latestVehicles = [];
let imageRequest = 0;
let lastMaintenance = "";


// fetch có giới hạn thời gian để không bị treo
async function getJSON(url, options = {}) {
    const response = await fetch(url, {
        ...options, signal: AbortSignal.timeout(5000)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || "Lỗi Server");
    return data;
}

// Chỉ sửa DOM khi nội dung thật sự đổi
function setText(id, value) {
    const element = document.getElementById(id);
    if (element.textContent !== value) element.textContent = value;
}

// Lần gọi sau chỉ bắt đầu khi lần trước đã xong, nên request không chồng nhau
async function poll(task, delay) {
    if (!document.hidden) await task();
    setTimeout(() => poll(task, delay), delay);
}

function setLive(text, state) {
    setText("live-text", text);
    document.querySelector(".live-status").dataset.state = state;
}


function getSelectedVehicle() {
    return latestVehicles.find(
        car => car.car_id === selectedCar
    );
}


function selectCar(carId) {
    selectedCar = carId;

    document.querySelectorAll(".car-card").forEach(card => {
        card.classList.toggle(
            "active",
            card.dataset.car === carId
        );
    });

    const image = document.getElementById("selected-image");
    const panel = document.querySelector(".detail-image");

    panel.classList.remove("zoom");
    image.style.opacity = "0";

    // Tải ảnh xong mới đổi; bỏ qua ảnh cũ nếu người dùng đã chọn xe khác
    const ticket = ++imageRequest;
    const loader = new Image();
    loader.onload = loader.onerror = () => {
        if (ticket !== imageRequest) return;
        image.src = loader.src;
        image.style.opacity = "1";
        panel.classList.add("zoom");
    };
    loader.src = carImages[carId];

    document.getElementById("maintenance-result").textContent = "";

    document.getElementById("selected-name").textContent =
        carNames[carId];

    document.getElementById("detail-name").textContent =
        carNames[carId];

    document.getElementById("selected-brand").textContent =
        carBrands[carId];

    document.getElementById("selected-id").textContent =
        carId;

    updateSelectedVehicle();
}


function updateSelectedVehicle() {
    const car = getSelectedVehicle();

    if (!car) {
        document.getElementById("connection-status").textContent =
            "OFFLINE";

        document.getElementById("connection-status").className =
            "status offline";

        return;
    }

    const status = document.getElementById("connection-status");
    setText("connection-status", car.online ? "ONLINE" : "OFFLINE");
    status.className = car.online ? "status online" : "status offline";

    setText("speed", Number(car.speed).toFixed(0));
    setText("temperature", Number(car.temperature).toFixed(1));
    setText("fuel", Number(car.fuel).toFixed(1));
    setText("tire-pressure", Number(car.tire_pressure).toFixed(1));
    setText("updated-at", car.updated_at || "Chưa có dữ liệu");

    document.getElementById("fuel-bar").style.width =
        Math.max(0, Math.min(100, car.fuel)) + "%";

    // Cảnh báo nếu thông số vượt ngưỡng mô phỏng
    const temperatureElement =
        document.getElementById("temperature");

    temperatureElement.style.color =
        car.temperature > 100 ? "#ff606b" : "#ffffff";

    const fuelElement = document.getElementById("fuel");

    fuelElement.style.color =
        car.fuel < 15 ? "#ff606b" : "#ffffff";

    const tireElement =
        document.getElementById("tire-pressure");

    tireElement.style.color =
        (car.tire_pressure < 28 || car.tire_pressure > 35)
            ? "#ff606b"
            : "#ffffff";
}


async function loadVehicles() {
    try {
        latestVehicles = await getJSON("/api/vehicles");

        const count = latestVehicles.filter(car => car.online).length;
        setText("online-count", String(count));
        setLive(count ? "SYSTEM LIVE" : "CHỜ DỮ LIỆU TỪ XE",
                count ? "live" : "waiting");

        document.querySelectorAll(".car-card").forEach(card => {
            const car = latestVehicles.find(
                item => item.car_id === card.dataset.car
            );

            if (car) {
                card.querySelector(".car-speed").textContent =
                    Number(car.speed).toFixed(0) + " km/h";
            }
        });

        updateSelectedVehicle();

    } catch (error) {
        console.error("Lỗi cập nhật xe:", error);
        setLive("MẤT KẾT NỐI, ĐANG THỬ LẠI", "lost");
        latestVehicles = latestVehicles.map(car => ({ ...car, online: false }));
        setText("online-count", "0");
        updateSelectedVehicle();
    }
}


async function sendMaintenance() {
    const resultElement =
        document.getElementById("maintenance-result");

    const button = document.getElementById("maintenance-btn");
    button.disabled = true;
    resultElement.textContent = "Đang gửi yêu cầu...";

    try {
        const result = await getJSON("/api/maintenance", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                car_id: selectedCar,
                message: "Yêu cầu kiểm tra và bảo dưỡng xe " +
                    carNames[selectedCar]
            })
        });

        resultElement.textContent = result.message ||
            "Đã gửi yêu cầu.";

        if (result.status === "success") {
            loadMaintenance();
        }

    } catch (error) {
        resultElement.textContent =
            "Không gửi được. Hãy kiểm tra server.py rồi thử lại.";
    } finally {
        button.disabled = false;
    }
}


async function loadMaintenance() {
    try {
        const records = await getJSON("/api/maintenance");
        const snapshot = JSON.stringify(records);
        if (snapshot === lastMaintenance) return;
        lastMaintenance = snapshot;

        const list = document.getElementById("maintenance-list");
        list.innerHTML = "";

        if (records.length === 0) {
            list.textContent = "Chưa có yêu cầu bảo dưỡng.";
            return;
        }

        records.forEach(record => {
            const item = document.createElement("div");
            item.className = "maintenance-item";

            const title = document.createElement("strong");
            title.textContent = record.car_id + " - ";

            const message = document.createElement("span");
            message.textContent = record.message + " | ";

            const time = document.createElement("small");
            time.textContent = record.created_at;

            item.append(title, message, time);
            list.appendChild(item);
        });

    } catch (error) {
        console.error("Lỗi lịch sử bảo dưỡng:", error);
    }
}


async function callRPC() {
    const distance = Number(
        document.getElementById("distance").value
    );

    const message = document.getElementById("rpc-message");
    const button = document.getElementById("rpc-btn");

    if (!Number.isFinite(distance) || distance <= 0 ||
        distance > 10000) {
        message.textContent =
            "Vui lòng nhập quãng đường từ 1 đến 10000 km.";
        return;
    }

    button.disabled = true;
    button.textContent = "ĐANG GỌI RPC...";
    message.textContent = "";

    try {
        const result = await getJSON("/api/rpc", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ distance })
        });

        if (result.status !== "success") {
            throw new Error(result.message);
        }

        document.getElementById("rpc-speed").textContent =
            result.average_speed + " km/h";

        document.getElementById("rpc-fuel").textContent =
            result.fuel_consumption + " lít";

        document.getElementById("rpc-time").textContent =
            result.travel_time + " giờ";

        message.textContent =
            "Server đã thực hiện RPC thành công.";

    } catch (error) {
        message.textContent =
            error.message || "Không thể gọi RPC.";
    } finally {
        button.disabled = false;
        button.textContent = "GỌI RPC VÀ TÍNH TOÁN";
    }
}


// Sự kiện chọn xe
document.querySelectorAll(".car-card").forEach(card => {
    card.addEventListener("click", () => {
        selectCar(card.dataset.car);
    });
});

// Sự kiện bảo dưỡng và RPC
document.getElementById("maintenance-btn")
    .addEventListener("click", sendMaintenance);

document.getElementById("rpc-btn")
    .addEventListener("click", callRPC);


// Cập nhật dữ liệu liên tục
selectCar("CAR001");
poll(loadVehicles, 1000);
poll(loadMaintenance, 3000);
