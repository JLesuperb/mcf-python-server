import serial
import time

SOH = 0x01
ETX = 0x03
AMB = 0x05
BRK = 0x04


class MCFDevice:
    def __init__(self, port="COM9", baudrate=115200, timeout=1):
        self.ser = serial.Serial(port, baudrate, timeout=timeout)
        self.seq = 0x20

    # -------------------------------------------
    # Sequence number (20h–FFh)
    # -------------------------------------------
    def next_seq(self):
        self.seq += 1
        if self.seq > 0xFE:
            self.seq = 0x20
        return self.seq

    # -------------------------------------------
    # Build command frame (VALIDATED)
    # -------------------------------------------
    def build_command(self, cmd, data=b""):
        seq = self.next_seq()

        # LEN counts: LEN + SEQ + CMD + DATA + AMB
        count = 1 + 1 + 1 + len(data) + 1
        len_byte = (count + 0x20) & 0xFF

        frame = bytearray()
        frame.append(SOH)
        frame.append(len_byte)
        frame.append(seq)
        frame.append(cmd)
        frame.extend(data)
        frame.append(AMB)

        # BCC = SUM(LEN..AMB)
        checksum_area = frame[1:]
        checksum = sum(checksum_area) & 0xFFFF

        # Convert to ASCII HEX ("010C")
        bcc_hex = f"{checksum:04X}"
        for c in bcc_hex:
            frame.append(ord(c))

        frame.append(ETX)
        return bytes(frame)

    # -------------------------------------------
    # Send command + receive full frame
    # -------------------------------------------
    def send_command(self, cmd, data=b"", retries=3):
        packet = self.build_command(cmd, data)
        print("FRAME SENT:", packet.hex(" ").upper())

        for attempt in range(retries):
            self.ser.write(packet)

            start = time.time()
            while True:
                b = self.ser.read(1)

                if not b:
                    if time.time() - start > 2.0:
                        raise TimeoutError("Timeout waiting for MCF response")
                    continue

                # NAK → resend
                if b == b'\x15':
                    print("MCF → NAK → RESEND...")
                    break

                # SYN → wait
                if b == b'\x16':
                    print("MCF → SYN (processing)...")
                    continue

                # SOH → start of valid frame
                if b == b'\x01':
                    len_byte = self.ser.read(1)
                    if not len_byte:
                        raise Exception("Invalid response: missing LEN")

                    LEN = len_byte[0]
                    expected = LEN - 0x20  # payload length

                    # Read: payload + BCC(4) + ETX(1)
                    payload = self.ser.read(expected + 5)
                    return b + len_byte + payload

        raise Exception("MCF did not respond properly after retries")

    # -------------------------------------------
    # Extract ONLY DATA (skip BRK, STA, AMB, BCC, ETX)
    # -------------------------------------------
    def extract_data(self, frame):
        LEN = frame[1]
        expected = LEN - 0x20

        # Data length = expected - (SEQ + CMD + BRK + STA(6) + AMB)
        data_len = expected - (1 + 1 + 1 + 6 + 1)

        data_start = 4
        data_end = data_start + data_len

        return frame[data_start:data_end].decode("utf-8", errors="replace")

    # -------------------------------------------
    # Extract STA bytes
    # -------------------------------------------
    def extract_sta(self, frame):
        LEN = frame[1]
        expected = LEN - 0x20

        # locate BRK
        data_len = expected - (1 + 1 + 1 + 6 + 1)
        brk_pos = 4 + data_len
        sta_start = brk_pos + 1
        sta_end = sta_start + 6

        return frame[sta_start:sta_end]

    # -------------------------------------------
    # C1h — Machine Status
    # -------------------------------------------
    def get_mcf_status(self):
        frame = self.send_command(0xC1)

        data = self.extract_data(frame)
        fields = data.split(",")

        taxes_raw = fields[11:27]
        taxes = [t.replace("\x04", "").replace("\x05", "").strip() for t in taxes_raw]

        return {
            "MID": fields[0],
            "NIF": fields[1],
            "DT": fields[2],
            "TC": fields[3],
            "FVC": fields[4],
            "FRC": fields[5],
            "DFDT": fields[6],
            "DFT": fields[7],
            "DFS": fields[8],
            "DFN": fields[9],
            "DMV": fields[10],
            "TAX": taxes
        }, "OK"

    # -------------------------------------------
    # C2h — Server Connection Status
    # -------------------------------------------
    def get_server_status(self, restart=False):
        data = b"RESTART" if restart else b""

        frame = self.send_command(0xC2, data=data)

        text = self.extract_data(frame)
        parts = text.split(",")

        result = {
            "EC": parts[0],
            "DC": parts[1],
            "DT": parts[2],
            "STA": parts[3]
        }
        if len(parts) > 4:
            error = parts[4]
            # Clean BRK (0x04), AMB (0x05), NULL, etc.
            error = error.replace("\x04", "").replace("\x05", "").strip()
            result["ER"] = error

        return result, "OK"

    # -------------------------------------------
    # 2Bh — Full Taxpayer Information
    # -------------------------------------------
    def get_full_taxpayer_info(self):
        """
        Returns all taxpayer fields at once:
        - I0: Name
        - I1: Address
        - I2: City
        - I3: Phone
        - I4: Email
        """
        fields = {}
        for key in ("I0", "I1", "I2", "I3", "I4"):
            frame = self.send_command(0x2B, data=key.encode("utf-8"))
            text = self.extract_data(frame)
            value = text.replace("\x04", "").replace("\x05", "").strip()
            fields[key] = value

        return {
            "name": fields["I0"],
            "address": fields["I1"],
            "city": fields["I2"],
            "phone": fields["I3"],
            "email": fields["I4"]
        }, "OK"

    # -------------------------------------------
    # C3h — Full Client Information (extended CTYPE)
    # -------------------------------------------

    def set_client_info(
            self,
            nif: str,
            name: str,
            address: str = "",
            phone: str = "",
            email: str = "",
            rccm: str = "",
            ctype: str = "PP"
    ):
        """
        Sends complete client information to the MCF:
        CNIF, CNOM, CADD, CTEL, CEML, CRCCM, CTYPE
        """

        # Validate allowed client types
        allowed_types = {"PP", "PM", "PC", "PL", "AO"}

        ctype = ctype.strip().upper()

        if ctype not in allowed_types:
            raise ValueError(
                f"Invalid CTYPE '{ctype}'. Must be one of {', '.join(allowed_types)}."
            )

        csv_data = f"{nif},{name},{address},{phone},{email},{rccm},{ctype}"
        data_bytes = csv_data.encode("utf-8")

        frame = self.send_command(0xC3, data=data_bytes)

        # Extract returned text (usually empty)
        text = self.extract_data(frame)
        text = text.replace("\x04", "").replace("\x05", "").strip()

        return {
            "message": "Client info accepted",
            "data": text,
            "sent": {
                "CNIF": nif,
                "CNOM": name,
                "CADD": address,
                "CTEL": phone,
                "CEML": email,
                "CRCCM": rccm,
                "CTYPE": ctype
            }
        }, "OK"

    # -------------------------------------------
    # Shutdown
    # -------------------------------------------
    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
