from fastapi import FastAPI, HTTPException, status, Response
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

# Dữ liệu
carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh",
        "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem",
        "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post",
        "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = []

# Schema


class CarrierCreate(BaseModel):
    code: str
    name: str
    max_weight_capacity: int
    status: str


class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int
    dispatch_date: str
    shift: str

# --- CARRIERS ---


@app.post('/carriers')
def add_carrier(data: CarrierCreate, response: Response):
    # 1. Validate đơn giản
    if len(data.name) < 3:
        raise HTTPException(
            status_code=400, detail="Name phải từ 3 ký tự trở lên")
    if data.max_weight_capacity <= 0:
        raise HTTPException(status_code=400, detail="Trọng tải phải lớn hơn 0")
    if data.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Status không hợp lệ")

    # 2. Kiểm tra trùng code
    for item in carriers:
        if item['code'] == data.code:
            raise HTTPException(status_code=400, detail="Code đã tồn tại")

    # 3. Thêm mới
    max_id = 0
    for item in carriers:
        if item['id'] > max_id:
            max_id = item['id']

    new_carrier = {
        "id": max_id + 1,
        "code": data.code,
        "name": data.name,
        "max_weight_capacity": data.max_weight_capacity,
        "status": data.status
    }
    carriers.append(new_carrier)
    response.status_code = status.HTTP_201_CREATED
    return new_carrier


@app.get('/carriers')
def get_carriers(keyword: Optional[str] = None, status: Optional[str] = None, min_weight: Optional[int] = None):
    result = []
    for item in carriers:
        # Lọc theo điều kiện
        match = True
        if keyword and (keyword.lower() not in item['code'].lower() and keyword.lower() not in item['name'].lower()):
            match = False
        if status and item['status'] != status:
            match = False
        if min_weight and item['max_weight_capacity'] < min_weight:
            match = False

        if match:
            result.append(item)
    return result


@app.get('/carriers/{carrier_id}')
def get_carrier_by_id(carrier_id: int):
    for item in carriers:
        if item['id'] == carrier_id:
            return item
    raise HTTPException(status_code=404, detail="Carrier not found")

# --- SHIPMENTS ---


@app.post('/shipments')
def add_shipment(data: ShipmentCreate):
    # 1. Tìm carrier và kiểm tra điều kiện
    found_carrier = None
    for item in carriers:
        if item['id'] == data.carrier_id:
            found_carrier = item

    if not found_carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    if found_carrier['status'] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not active")
    if data.total_weight <= 0 or data.total_weight > found_carrier['max_weight_capacity']:
        raise HTTPException(status_code=400, detail="Trọng tải không hợp lệ")
    if data.shift not in ["MORNING", "AFTERNOON", "NIGHT"]:
        raise HTTPException(status_code=400, detail="Ca làm việc không hợp lệ")

    # 2. Kiểm tra trùng lịch
    for s in shipments:
        if s['carrier_id'] == data.carrier_id and s['dispatch_date'] == data.dispatch_date and s['shift'] == data.shift:
            raise HTTPException(
                status_code=400, detail="Carrier đã có lịch vào ca này")

    # 3. Lưu
    new_s = data.dict()
    new_s['id'] = len(shipments) + 1
    shipments.append(new_s)
    return new_s


@app.get('/shipments')
def get_shipments():
    return shipments
