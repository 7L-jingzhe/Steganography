import cv2
import struct
import os


def read_binary_file(file_path):
    """
    读取二进制文件并返回文件内容和后缀名
    """
    try:
        with open(file_path, "rb") as file:
            binary_data = file.read()

        # 获取文件后缀名
        _, file_extension = os.path.splitext(file_path)
        file_extension = file_extension.lstrip(".")  # 去掉点号

        return binary_data, file_extension
    except FileNotFoundError:
        print(f"错误：找不到文件 {file_path}")
        return None, None
    except Exception as e:
        print(f"读取文件时发生错误：{e}")
        return None, None


def binary_data_to_bit_list(binary_data):
    """
    将二进制数据转换为位列表
    """
    data_list = []
    for byte in binary_data:
        # 将每个字节转换为8位二进制字符串
        binary_byte = format(byte, "08b")
        # 将每个位添加到数据列表
        for bit in binary_byte:
            data_list.append(int(bit))
    return data_list


def build_header_info(file_extension, data_size_bits):
    """
    构建头部信息位列表
    """
    header_list = []

    # 文件后缀名
    extension_bytes = file_extension.encode("ascii")
    extension_length = len(extension_bytes)

    # 数据大小（32位无符号整数）
    data_size_bytes = struct.pack(">I", data_size_bits)  # 大端序，4字节

    # 添加文件后缀名长度（1字节）
    header_list.extend([int(bit) for bit in format(extension_length, "08b")])

    # 添加文件后缀名
    for byte in extension_bytes:
        header_list.extend([int(bit) for bit in format(byte, "08b")])

    # 添加数据大小（4字节）
    for byte in data_size_bytes:
        header_list.extend([int(bit) for bit in format(byte, "08b")])

    return header_list


def load_image(image_path):
    """
    加载图片并确保有透明度通道
    """
    try:
        img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
        if img is None:
            print(f"错误：无法读取图片文件 {image_path}")
            return None

        # 检查图片格式，确保有透明度通道
        if img.shape[2] < 4:
            print("警告：输入图片没有透明度通道，将创建带透明度通道的图片")
            # 如果图片没有透明度通道，转换为RGBA格式
            img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)

        return img
    except Exception as e:
        print(f"读取图片时发生错误：{e}")
        return None


def transform_value(value, bit):
    """
    将位数据写如到对应的通道值中
    """
    if bit == 0:
        return value & 0b11111110  # 二进制最后一位置0
    else:
        return value | 0b00000001  # 二进制最后一位置1


def embed_bits_into_image(img, full_data_list):
    """
    将位列表嵌入到图片中
    """
    height, width, channels = img.shape

    # 计算图片最大可容纳的数据量
    max_capacity = height * width * 4  # 每个像素有4个通道
    if len(full_data_list) > max_capacity:
        print(f"错误：数据量({len(full_data_list)}位)超过图片容量({max_capacity}位)")
        return None, 0

    # 定义指针，记录数据列表上的读取位置
    pointer = 0

    # 按每个像素的r、g、b和透明度通道的顺序遍历图片的每个像素
    for y in range(height):
        for x in range(width):
            # 获取当前像素的BGR和透明度值
            # OpenCV的通道顺序是B,G,R,A
            b, g, r, a = img[y, x]

            # 处理蓝色通道
            if pointer < len(full_data_list):
                b = transform_value(b, full_data_list[pointer])
                pointer += 1

            # 处理绿色通道
            if pointer < len(full_data_list):
                g = transform_value(g, full_data_list[pointer])
                pointer += 1

            # 处理红色通道
            if pointer < len(full_data_list):
                r = transform_value(r, full_data_list[pointer])
                pointer += 1

            # 处理透明度通道
            if pointer < len(full_data_list):
                a = transform_value(a, full_data_list[pointer])
                pointer += 1

            # 更新像素值
            img[y, x] = [b, g, r, a]

            # 如果数据已经全部编码完成，提前退出循环
            if pointer >= len(full_data_list):
                break
        if pointer >= len(full_data_list):
            break

    return img, pointer


def save_image(img, output_path):
    """
    保存图片到文件
    """
    try:
        success = cv2.imwrite(output_path, img)
        return success
    except Exception as e:
        print(f"保存图片时发生错误：{e}")
        return False


def encryption(
    input_file="input.txt", image_file="input.png", output_file="output.png"
):
    """
    主函数：进行加密，将数据编码到图片中
    """
    # 读取二进制文件
    binary_data, file_extension = read_binary_file(input_file)
    if binary_data is None:
        return

    # 计算数据大小（以位为单位）
    data_size_bits = len(binary_data) * 8

    # 将二进制数据转换为位列表
    data_list = binary_data_to_bit_list(binary_data)

    # 构建头部信息
    header_list = build_header_info(file_extension, data_size_bits)

    # 将头部信息和数据合并
    full_data_list = header_list + data_list

    print(f"成功读取数据，共 {len(full_data_list)} 位二进制数据")
    print(f"文件后缀名: {file_extension}")
    print(f"数据大小: {data_size_bits} 位")

    # 加载图片
    img = load_image(image_file)
    if img is None:
        return

    height, width, channels = img.shape
    print(f"图片尺寸：{width}x{height}, 通道数：{channels}")

    # 将数据嵌入图片
    encoded_img, encoded_bits = embed_bits_into_image(img, full_data_list)
    if encoded_img is None:
        return

    # 计算图片最大可容纳的数据量
    max_capacity = height * width * 4  # 每个像素有4个通道

    # 保存图片
    success = save_image(encoded_img, output_file)
    if success:
        print(f"成功编码数据到 {output_file}")
        print(f"共编码了 {encoded_bits} 位二进制数据")
        print(
            f"数据利用率：{encoded_bits}/{max_capacity} ({encoded_bits / max_capacity * 100:.2f}%)"
        )
    else:
        print("错误：保存图片失败")


if __name__ == "__main__":
    # 执行编码
    encryption()
