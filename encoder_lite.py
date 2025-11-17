import cv2
import struct


def read_binary_file(file_path):
    """
    读取二进制文件并返回文件内容
    """
    try:
        with open(file_path, "rb") as file:
            binary_data = file.read()

        file_name = file_path.split("/")[-1]

        return binary_data, file_name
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


def build_header_info(file_extension, data_size_bits, mode=False):
    """
    构建头部信息位列表
    """
    header_list = []

    # 文件名
    extension_bytes = file_extension.encode("utf-8")
    extension_length = len(extension_bytes)

    # 数据大小（32位无符号整数）
    data_size_bytes = struct.pack(">I", data_size_bits)  # 大端序，4字节

    # 添加大文件判断
    if not mode:
        header_list.append(0)
    else:
        header_list.append(1)

    # 添加文件名长度（1字节）
    header_list.extend([int(bit) for bit in format(extension_length, "08b")])

    # 添加文件名
    for byte in extension_bytes:
        header_list.extend([int(bit) for bit in format(byte, "08b")])

    # 添加数据大小（4字节）
    for byte in data_size_bytes:
        header_list.extend([int(bit) for bit in format(byte, "08b")])

    return header_list


def load_image(image_path):
    """
    加载图片并自适应通道数量
    """
    try:
        img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
        if img is None:
            print(f"错误：无法读取图片文件 {image_path}")
            return None

        # 检查图片格式，确保有透明度通道
        # if img.shape[2] < 4:
        #     print("警告：输入图片没有透明度通道，将创建带透明度通道的图片")
        #     # 如果图片没有透明度通道，转换为RGBA格式
        #     img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)

        return img
    except Exception as e:
        print(f"读取图片时发生错误：{e}")
        return None


def transform_value(pixel, bit_list):
    """
    将位数据写入到对应的通道值中
    """
    n = min(len(pixel), len(bit_list))
    for i in range(n):
        # 处理通道值
        if bit_list[i] == 0:
            pixel[i] = pixel[i] & 0b11111110  # 二进制最后一位置0
        else:
            pixel[i] = pixel[i] | 0b00000001  # 二进制最后一位置1

    return pixel


def embed_bits_into_image(img, full_data_list):
    """
    将位列表嵌入到图片中
    """
    height, width, channels = img.shape

    # 计算图片最大可容纳的数据量
    max_capacity = height * width * channels
    if len(full_data_list) > max_capacity:
        print(f"错误：数据量({len(full_data_list)}位)超过图片容量({max_capacity}位)")
        return None, 0

    # 定义指针，记录数据列表上的读取位置
    pointer = 0

    # 按每个像素的通道的顺序遍历图片的每个像素
    for y in range(height):
        for x in range(width):
            # 检查是否还有数据需要编码
            if pointer >= len(full_data_list):
                break

            # 获取当前像素的通道值
            pixel = img[y, x].copy()  # 使用copy避免修改原数组

            # 计算这个像素可以编码多少位数据
            bits_to_encode = min(channels, len(full_data_list) - pointer)

            # 提取需要编码的位数据
            bit_list = full_data_list[pointer : pointer + bits_to_encode]

            # 更新像素值
            transformed_pixel = transform_value(pixel, bit_list)
            img[y, x] = transformed_pixel

            # 更新指针位置
            pointer += bits_to_encode

        # 检查是否已经编码完所有数据
        if pointer >= len(full_data_list):
            break

    return img, pointer


def save_image(img, output_path):
    """
    保存图片到文件，支持中文路径
    """
    try:
        # 使用imencode将图像编码为内存缓冲区
        success, encoded_image = cv2.imencode(".png", img)
        if success:
            # 将编码后的图像写入文件
            with open(output_path, "wb") as f:
                f.write(encoded_image)
            return True
        else:
            print("图片编码失败")
            return False
    except Exception as e:
        print(f"保存图片时发生错误：{e}")
        return False


def encoder(input_file="input.txt", image_file="input.png", output_file="output.png"):
    """
    主函数：进行加密，将数据编码到图片中
    ***警告***
        不要输出jpg格式的图片，jpg图片是有损压缩，无法有效储存数据
    """
    # 输出格式检查
    print(output_file)
    if output_file.lower().endswith(".jpg"):
        print("警告：输出图片不能为jpg格式，默认改为png")
        output_file = output_file.replace(".jpg", ".png")

    # 读取二进制文件
    binary_data, file_name = read_binary_file(input_file)
    if binary_data is None:
        return None, None, None

    # 计算数据大小（以位为单位）
    data_size_bits = len(binary_data) * 8

    # 将二进制数据转换为位列表
    data_list = binary_data_to_bit_list(binary_data)

    # 构建头部信息
    header_list = build_header_info(file_name, data_size_bits)

    # 将头部信息和数据合并
    full_data_list = header_list + data_list

    print(f"成功读取数据，共 {len(full_data_list)} 位二进制数据")
    print(f"文件名: {file_name}")
    print(f"数据大小: {data_size_bits} 位")

    # 加载图片
    img = load_image(image_file)
    if img is None:
        return None, None, None

    height, width, channels = img.shape
    print(f"图片尺寸：{width}x{height}, 通道数：{channels}")

    # 将数据嵌入图片
    encoded_img, encoded_bits = embed_bits_into_image(img, full_data_list)
    if encoded_img is None:
        return img, data_list, file_name

    # 计算图片最大可容纳的数据量
    max_capacity = height * width * channels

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

    return True, [], file_name


if __name__ == "__main__":
    # 执行编码
    encoder(
        input_file="input/create-process.cpp",
        image_file="input/image/input.png",
        output_file="output/output.jpg",
    )
