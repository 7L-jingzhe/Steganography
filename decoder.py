import cv2
import struct


def decode_data_from_image():
    """从编码的图片中解码数据"""
    try:
        img = cv2.imread("output.png", cv2.IMREAD_UNCHANGED)
        if img is None:
            print("错误：无法读取output.png文件")
            return

        height, width, channels = img.shape
        decoded_data_list = []

        # 遍历图片提取数据
        for y in range(height):
            for x in range(width):
                b, g, r, a = img[y, x]

                # 提取每个通道的最后一位
                decoded_data_list.append(b & 1)  # 蓝色通道
                decoded_data_list.append(g & 1)  # 绿色通道
                decoded_data_list.append(r & 1)  # 红色通道
                decoded_data_list.append(a & 1)  # 透明度通道

        # 解析头部信息
        # 1. 第一个字节是文件后缀名长度
        extension_length_bits = decoded_data_list[0:8]
        extension_length = int("".join(str(bit) for bit in extension_length_bits), 2)

        # 2. 接下来m个字节是文件后缀名
        extension_start = 8
        extension_end = extension_start + extension_length * 8
        extension_bits = decoded_data_list[extension_start:extension_end]

        extension_bytes = []
        for i in range(0, len(extension_bits), 8):
            byte_bits = extension_bits[i : i + 8]
            byte_val = int("".join(str(bit) for bit in byte_bits), 2)
            extension_bytes.append(byte_val)

        file_extension = bytes(extension_bytes).decode("ascii")

        # 3. 接下来4个字节是数据大小（以位为单位）
        data_size_start = extension_end
        data_size_end = data_size_start + 32  # 4字节 = 32位
        data_size_bits = decoded_data_list[data_size_start:data_size_end]

        data_size_bytes = []
        for i in range(0, len(data_size_bits), 8):
            byte_bits = data_size_bits[i : i + 8]
            byte_val = int("".join(str(bit) for bit in byte_bits), 2)
            data_size_bytes.append(byte_val)

        data_size = struct.unpack(">I", bytes(data_size_bytes))[0]  # 大端序

        print(f"文件后缀名: {file_extension}")
        print(f"数据大小: {data_size} 位")

        # 4. 提取实际数据
        data_start = data_size_end
        data_end = data_start + data_size
        data_bits = decoded_data_list[data_start:data_end]

        # 将位列表转换为字节
        bytes_data = []
        for i in range(0, len(data_bits), 8):
            if i + 8 <= len(data_bits):
                byte_str = "".join(str(bit) for bit in data_bits[i : i + 8])
                bytes_data.append(int(byte_str, 2))

        # 转换为原始数据
        original_data = bytes(bytes_data)

        # 尝试解码为文本
        try:
            decoded_text = original_data.decode("utf-8")
            print("解码后的文本内容（前1024个字符预览）：")
            print(decoded_text[:1023])
            output_filename = f"output.{file_extension}"

            # 写入到文件中
            with open(output_filename, "w", encoding="utf-8") as file:
                file.write(decoded_text)
            print(f"文本已成功保存到 {output_filename}")

        except Exception:
            print("数据包含非文本内容，已保存为二进制文件")
            output_filename = f"output.{file_extension}"
            with open(output_filename, "wb") as f:
                f.write(original_data)
            print(f"二进制数据已保存到 {output_filename}")

    except Exception as e:
        print(f"解码时发生错误：{e}")


if __name__ == "__main__":
    # 解码
    decode_data_from_image()
