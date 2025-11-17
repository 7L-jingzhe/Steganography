import cv2
import struct


def load_encoded_image(image_path):
    """
    加载加密后的图片
    """
    try:
        img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
        if img is None:
            print(f"错误：无法读取图片文件 {image_path}")
            return None
        print("图片大小与通道数:", *img.shape)
        return img
    except Exception as e:
        print(f"读取图片时发生错误：{e}")
        return None


def extract_bits_from_image(img):
    """
    从图片中提取所有通道的最低有效位
    """
    height, width, channels = img.shape
    decoded_data_list = []

    # 遍历图片提取数据
    for y in range(height):
        for x in range(width):
            # b, g, r, a = img[y, x]
            #
            # # 提取每个通道的最后一位
            # decoded_data_list.append(b & 1)  # 蓝色通道
            # decoded_data_list.append(g & 1)  # 绿色通道
            # decoded_data_list.append(r & 1)  # 红色通道
            # decoded_data_list.append(a & 1)  # 透明度通道

            # 提取每个通道的位数据
            for value in img[y, x]:
                decoded_data_list.append(value & 1)

    return decoded_data_list


def parse_header(bit_list):
    """
    解析头部信息
    """
    # 0. 第一位是大文件判断
    mode = bit_list[0]

    # 1. 接下来1个字节是文件名长度
    extension_length_bits = bit_list[1:9]
    extension_length = int("".join(str(bit) for bit in extension_length_bits), 2)

    # 2. 接下来m个字节是文件名
    extension_start = 9
    extension_end = extension_start + extension_length * 8
    extension_bits = bit_list[extension_start:extension_end]

    extension_bytes = []
    for i in range(0, len(extension_bits), 8):
        byte_bits = extension_bits[i : i + 8]
        byte_val = int("".join(str(bit) for bit in byte_bits), 2)
        extension_bytes.append(byte_val)

    try:
        file_name = bytes(extension_bytes).decode("utf-8")  # 改为UTF-8编码
    except UnicodeDecodeError as e:
        print("在解码文件名时发生错误", e)
        print("使用默认文件名:output.txt")
        file_name = "output.txt"
    except Exception as fallback_error:
        # 其他错误则向上传递
        raise fallback_error

    # 3. 接下来4个字节是数据大小（以位为单位）
    data_size_start = extension_end
    data_size_end = data_size_start + 32  # 4字节 = 32位
    data_size_bits = bit_list[data_size_start:data_size_end]

    data_size_bytes = []
    for i in range(0, len(data_size_bits), 8):
        if i + 8 <= len(data_size_bits):  # 确保不会越界
            byte_bits = data_size_bits[i : i + 8]
            byte_val = int("".join(str(bit) for bit in byte_bits), 2)
            data_size_bytes.append(byte_val)

    # 确保有4个字节用于解包
    if len(data_size_bytes) == 4:
        data_size = struct.unpack(">I", bytes(data_size_bytes))[0]  # 大端序
    else:
        print("错误：数据大小头部信息不完整")
        data_size = 0

    return mode, file_name, data_size, data_size_end


def extract_data_bits(bit_list, data_start, data_size):
    """
    从位列表中提取实际数据位
    """
    data_end = data_start + data_size
    data_bits = bit_list[data_start:data_end]
    return data_bits


def bits_to_bytes(bit_list):
    """
    将位列表转换为字节
    """
    bytes_data = []
    for i in range(0, len(bit_list), 8):
        if i + 8 <= len(bit_list):
            byte_str = "".join(str(bit) for bit in bit_list[i : i + 8])
            bytes_data.append(int(byte_str, 2))
    return bytes(bytes_data)


def save_decoded_data(original_data, file_name):
    """
    保存解码后的数据到文件
    """

    # 尝试解码为文本
    try:
        decoded_text = original_data.decode("utf-8")
        print("解码后的文本内容（前1024个字符预览）：")
        print(decoded_text[:1024] if len(decoded_text) > 1024 else decoded_text)

        # 写入到文件中
        with open(file_name, "w", encoding="utf-8") as file:
            file.write(decoded_text)
        print(f"文本已成功保存到 {file_name}")
        return True
    except Exception:
        print("数据包含非文本内容，已保存为二进制文件")
        with open(file_name, "wb") as f:
            f.write(original_data)
        print(f"二进制数据已保存到 {file_name}")
        return True


def decoder(image_path="output.png"):
    """
    主函数：从编码的图片中解码数据
    ***警告***
        不要读取jpg格式的图片，jpg图片是有损压缩，无法有效储存数据
    """
    try:
        # 加载编码后的图片
        img = load_encoded_image(image_path)
        if img is None:
            return None, None

        # 从图片中提取所有位
        decoded_data_list = extract_bits_from_image(img)

        # 解析头部信息
        mode, file_name, data_size, data_size_end = parse_header(decoded_data_list)

        print(f"是否为大文件：{mode}")
        print(f"文件名: {file_name}")
        print(f"数据大小: {data_size} 位")

        # 提取实际数据位
        data_bits = extract_data_bits(decoded_data_list, data_size_end, data_size)

        # 返回大文件数据
        if mode == 1:
            return file_name, data_bits

        # 将位列表转换为字节
        original_data = bits_to_bytes(data_bits)

        # 保存解码后的数据
        success = save_decoded_data(original_data, f"output/{file_name}")

        if not success:
            print("保存解码数据失败")

    except Exception as e:
        print(f"解码时发生错误：{e}")

    return None, None


if __name__ == "__main__":
    # 解码
    decoder(image_path="output/output.png")
