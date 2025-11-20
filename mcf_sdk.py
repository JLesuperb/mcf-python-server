import serial
import time

SOH = 0x01
ETX = 0x03
AMB = 0x05  # For commands
CMD_C1 = 0xC1  # C1h

# ------------------------------------------------------------
# MCF Serial Driver
# ------------------------------------------------------------
class MCFDevice:
    def __init__(self, port="COM9", baudrate=115200, timeout=1):
        self.port = serial.Serial(port, baudrate=baudrate, timeout=timeout)
        self.seq = 0x20

    def next_seq(self):
        self.seq += 1
        if self.seq > 0xFE:
            self.seq = 0x20
        return self.seq

    def compute_bcc(self, payload):
        total = sum(payload)
        hex_value = f"{total:04X}"
        return bytes([ord(c) for c in hex_value])

    def build_frame(self, cmd_hex, data_str=""):
        seq = self.next_seq()

        cmd = bytes([cmd_hex])
        data = data_str.encode("utf-8")

        # LEN counts itself + SEQ + CMD + DATA + AMB
        count = 1 + 1 + 1 + len(data) + 1
        LEN = count + 0x20

        payload = bytes([LEN, seq]) + cmd + data + bytes([AMB])
        bcc = self.compute_bcc(payload)

        frame = bytes([SOH]) + payload + bcc + bytes([ETX])
        return frame

    def read_response(self):
        first = self.port.read(1)
        if not first:
            return None, "TIMEOUT"
        if first == b'\x15':
            return None, "NAK"
        if first == b'\x16':
            return None, "SYN"
        if first != b'\x01':
            return None, "INVALID_START"

        LEN = self.port.read(1)
        if not LEN:
            return None, "TIMEOUT"

        lvalue = LEN[0] - 0x20
        payload = self.port.read(lvalue)
        if len(payload) != lvalue:
            return None, "INCOMPLETE"

        bcc = self.port.read(4)
        etx = self.port.read(1)

        return {"LEN": LEN, "payload": payload, "bcc": bcc, "etx": etx}, "OK"

    def send(self, cmd_hex, data=""):
        frame = self.build_frame(cmd_hex, data)
        print("FRAME SENT:", frame.hex(" ").upper())
        self.port.write(frame)

        while True:
            resp, status = self.read_response()
            if status == "SYN":
                time.sleep(0.1)
                continue
            return resp, status

    # ------------------------------------------------------------
    # ⭐ NEW: C1h — MCF Status
    # ------------------------------------------------------------

    def get_mcf_status(self):
        resp, status = self.send(0xC1, "")

        if status != "OK":
            return None, status

        payload = resp["payload"]
        data_field = payload[2:-7]  # remove SEQ, CMD, BRK, STA
        text = data_field.decode("utf-8")

        parts = text.split(",")

        # According to protocol: MID,NIF,DT,TC,FVC,FRC,DFDT,DFT,DFS,DFN,DMV,TAXA...TAXP
        result = {
            "MID": parts[0],
            "NIF": parts[1],
            "DT": parts[2],
            "TC": parts[3],
            "FVC": parts[4],
            "FRC": parts[5],
            "DFDT": parts[6],
            "DFT": parts[7],
            "DFS": parts[8],
            "DFN": parts[9],
            "DMV": parts[10],
            "TAX": parts[11:]  # TAXA → TAXP (15 values)
        }

        return result, "OK"