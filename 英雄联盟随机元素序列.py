import copy, json, os, pyperclip, re, win32clipboard
from typing import Any, Callable, Iterator, Iterable, Literal, NotRequired, Optional, TypedDict
from collections import deque
from pywintypes import HANDLEType

#第一部分：PR剪贴板仿真模拟（Part 1: PR clipboard simulation）
class ClipboardUtils:
    '''
    剪贴板方法集。专门处理系统剪贴板。<br>Clipboard method set. Specially designed for handling the system clipboard.
    
    该类没有任何实例属性。该类只收集一些方法。所有方法都是类方法，可直接引用该类调用。<br>This class doesn't have any instance attributes. The class serves merely as a collection of methods. All of these methods are class methods and can be invoked by referencing the class directly.
    '''
    STANDARD_FORMATS: dict[int, str] = {
        win32clipboard.CF_BITMAP: "CF_BITMAP",
        win32clipboard.CF_DIB: "CF_DIB",
        win32clipboard.CF_DIBV5: "CF_DIBV5",
        win32clipboard.CF_DIF: "CF_DIF",
        win32clipboard.CF_DSPBITMAP: "CF_DSPBITMAP",
        win32clipboard.CF_DSPENHMETAFILE: "CF_DSPENHMETAFILE",
        win32clipboard.CF_DSPMETAFILEPICT: "CF_DSPMETAFILEPICT",
        win32clipboard.CF_DSPTEXT: "CF_DSPTEXT",
        win32clipboard.CF_ENHMETAFILE: "CF_ENHMETAFILE",
        win32clipboard.CF_HDROP: "CF_HDROP",
        win32clipboard.CF_LOCALE: "CF_LOCALE",
        win32clipboard.CF_MAX: "CF_MAX",
        win32clipboard.CF_METAFILEPICT: "CF_METAFILEPICT",
        win32clipboard.CF_OEMTEXT: "CF_OEMTEXT",
        win32clipboard.CF_OWNERDISPLAY: "CF_OWNERDISPLAY",
        win32clipboard.CF_PALETTE: "CF_PALETTE",
        win32clipboard.CF_PENDATA: "CF_PENDATA",
        win32clipboard.CF_RIFF: "CF_RIFF",
        win32clipboard.CF_SYLK: "CF_SYLK",
        win32clipboard.CF_TEXT: "CF_TEXT",
        win32clipboard.CF_TIFF: "CF_TIFF",
        win32clipboard.CF_UNICODETEXT: "CF_UNICODETEXT",
        win32clipboard.CF_WAVE: "CF_WAVE"
    } #为每个预定义的格式编号指定一个名称（Specify each pre-defined format id with a name）
    REQUIRED_CLIPBOARD_FORMATS_PR: list[str] = ["DataObject", "CF_UNICODETEXT", "Photoshop Text", "Adobe Text Engine 2.0", "CF_LOCALE", "CF_TEXT", "CF_OEMTEXT"] #Premiere Pro软件的文本框涉及到的剪贴板格式（Clipboard formats involved in a text box of Premiere Pro software）
    clipboard_formats: dict[str, int] = {} #当前句柄的系统剪贴板格式字典，键是格式名称，值是格式序号（System clipboard format dictionary of the current handle. Each key is the format name and each value is the format id）
    
    @classmethod
    def get_clipboard_formats(cls, hWnd: Optional[HANDLEType] = None) -> dict[str, int]:
        '''
        获取当前剪贴板中的所有格式编号及其名称。<br>Get all available formats' ids and names in the current clipboard.
        
        :param hWnd: 窗口句柄。如果未指定，则使用当前活动的剪贴板窗口。<br>A handle to the window. If not specified, the currently active clipboard window will be used.
        :type hWnd: pywintypes.HANDLEType
        :return: 格式字典。键是名称，值是编号。<br>A format dictionary, where each key is a name and each value is an id.
        :rtype: dict[str, int]
        '''
        win32clipboard.OpenClipboard(hWnd)
        formats: dict[str, int] = {}
        current_formatId: int = 0
        while True:
            next_formatId: int = win32clipboard.EnumClipboardFormats(current_formatId)
            if next_formatId == 0:
                break
            elif next_formatId in cls.STANDARD_FORMATS:
                next_formatName: str = cls.STANDARD_FORMATS[next_formatId]
            else:
                try:
                    next_formatName = win32clipboard.GetClipboardFormatName(next_formatId)
                except:
                    next_formatName = str(next_formatId)        
            formats[next_formatName] = next_formatId
            current_formatId = next_formatId
        win32clipboard.CloseClipboard()
        return formats
    
    @classmethod
    def update_clipboard_formats(cls) -> None:
        '''
        更新当前句柄的系统剪贴板格式信息。<br>Update the system clipboard format information of the current handle.
        
        注意：如果想要在程序的生命周期内获取其它句柄的剪贴板格式信息，请采用以下步骤：<br>Note: To get the clipboard format information of other handles during the program lifecycle, please follow the steps below:
        1. 在本类的外部定义一个空的剪贴板格式字典。<br>Define an empty clipboard format dictionary outside this class.
        2. 调用获取剪贴板格式方法，并传入合适的剪贴板窗口句柄。<br>Call `get_clipboard_formats` method and pass the appropriate clipboard window handle into it.
        3. 最后用返回值来更新字典。<br>Finally, update the dictionary using the returned value.
        '''
        formats: dict[str, int] = cls.get_clipboard_formats() #这里不为窗口句柄参数指定任何内容，表明本方法只适用于当前句柄（Here `hWnd` parameter isn't specified with any value, which indicates that this method only applies to the current handle）
        cls.clipboard_formats.update(formats)
    
    #解析PR文本框剪贴板（Resolve PR textbox clipboard）
    @classmethod
    def traverse_PRClipboard_Photoshop_Text(cls, source: bytes, data: Any, indent_level: int = 0) -> bytes:
        '''
        遍历一段由格式名称为“Photoshop Text”的PR剪贴板转化而成的Python字典，将各键和值通过递归的形式追加到一个字符串中。<br>Traverse a Python dictionary converted from a PR clipboard with format name "Photoshop Text", and append all keys and values into a byte string recursively.
        
        :param source: 原始字节字符串。作为参数的同时也作为返回值。<br>The original byte string. It acts as both the parameter and the returned value.
        :type source: bytes
        :param data: 遍历PR剪贴板字典过程中的部分数据。<br>A part of PR clipboard dictionary data.
        :type data: Any
        :param indent_level: 缩进层数。默认为0。<br>Recursive layer. 0 by default.
        
            注意，Premiere Pro的文本框的剪贴板数据缩进写法和json数据的标准缩进写法有所不同，其缩进层数不能按照常规json的缩进来看待。因此`indent_level`不等于方法调用参数。<br>Note that the indentation of a piece of PR textbox clipboard data are somehow different from that of a piece pf json data, so the indentation can't directly inherit from that json's. Therefore, `indent_level` isn't equal to the method call level.
        :type indent_level: int
        '''
        if isinstance(data, dict):
            source += b"\n" + b"\t" * indent_level
            source += b"<<"
            indent_level += 1
            for (key, value) in data.items():
                source += b"\n" + b"\t" * indent_level
                source += b"/" + key.encode()
                source = cls.traverse_PRClipboard_Photoshop_Text(source, value, indent_level = indent_level)
            indent_level -= 1
            source += b"\n" + b"\t" * indent_level
            source += b">>"
        elif isinstance(data, list):
            if len(data) == 0:
                source += b" [ ]"
            else:
                if all(map(lambda x: isinstance(x, (int | float)), data)):
                    data_transform: list[str] = list(map(lambda x: "0.0" if x == 0 else str(x).replace("0.", ".") if x > -1 and x < 1 else str(x), data))
                    source += (" [ " + " ".join(data_transform) + " ]").encode() #在使用默认编码的情况下，字节字符串和字面字符串的形式一定是相同（Using the default encoding, the form of the literal string must be the same as the byte string）
                else:
                    source += b" ["
                    #indent_level += 1 #根据实际测试下来，方括号不会更改制表位个数（According to practice, square bracket doesn't change the number of tabs）
                    for elem in data:
                        source = cls.traverse_PRClipboard_Photoshop_Text(source, elem, indent_level = indent_level)
                    #indent_level -= 1
                    source += b"\n" + b"\t" * indent_level
                    source += b"]"
        else:
            source += b" "
            if isinstance(data, bytes):
                source += b"(%s)" %data
            elif isinstance(data, str):
                source += b"/" + data.encode()
            elif isinstance(data, bool):
                source += str(data).lower().encode()
            elif isinstance(data, int):
                source += str(data).encode()
            elif isinstance(data, float):
                data_norm: str = "0.0" if data == 0 else str(data).replace("0.", ".") if data > -1 and data < 1 else str(data)
                source += data_norm.encode()
            else:
                source += b"(%s)" %(data.encode())
        return source
    
    @classmethod
    def restore_PRClipboard_Photoshop_Text(cls, data: dict[str, Any]) -> bytes:
        '''
        将从PR文本框中复制到剪贴板中的内容中格式名称为“Photoshop Text”的文本解析成的Python字典还原成原始字节字符串。<br>Transform a Python dictionary parsed from the text with format name "Photoshop Text" in the content copied from a PR textbox into the raw byte string.
        
        如果这个字典曾经被json序列化过，那么需要处理字节串。只需要识别开头是“b"”以及结尾是“"”的字符串即可。<br>If this dictionary has been JSON serialized once, then the user should deal with the byte strings. Judge whether this string starts with 'b"' and ends with '"'.
        
        :param data: 格式名称为“Photoshop Text”的PR剪贴板的Json数据。<br>Json data from a PR clipboard with format name "Photoshop Text".
        :type data: dict[str, Any]
        :return: 原始字节字符串。<br>Raw byte string.
        :rtype: bytes
        '''
        source: bytes = cls.traverse_PRClipboard_Photoshop_Text(b"\n", data)
        return source
    
    @classmethod
    def traverse_PRClipboard_Adobe_Text_Engine_v2(cls, source: bytes, data: Any) -> bytes: #和“Photoshop Text”不同，“Adobe Text Engine 2.0”格式是没有缩进的（Different from "Photoshop Text", format "Adobe Text Engine 2.0" doesn't have any indentation）
        '''
        遍历一段由格式名称为“Adobe Text Engine 2.0”的PR剪贴板转化而成的Python字典，将各键和值通过递归的形式追加到一个字符串中。<br>Traverse a Python dictionary converted from a PR clipboard with format name "Adobe Text Engine 2.0", and append all keys and values into a byte string recursively.
        
        :param source: 原始字节字符串。作为参数的同时也作为返回值。<br>The original byte string. It acts as both the parameter and the returned value.
        :type source: bytes
        :param data: 遍历PR剪贴板字典过程中的部分数据。<br>A part of PR clipboard dictionary data.
        :type data: Any
        '''
        source += b" "
        if isinstance(data, dict):
            source += b"<<"
            for (key, value) in data.items():
                source += b" /" + key.encode()
                source = cls.traverse_PRClipboard_Adobe_Text_Engine_v2(source, value)
            source += b" >>"
        elif isinstance(data, list):
            if len(data) == 0:
                source += b"[ ]"
            else:
                if all(map(lambda x: isinstance(x, (int | float)), data)):
                    data_transform: list[str] = list(map(lambda x: "0.0" if x == 0 else str(x).replace("0.", ".") if x > -1 and x < 1 else str(x), data))
                    source += ("[ " + " ".join(data_transform) + " ]").encode() #在使用默认编码的情况下，字节字符串和字面字符串的形式一定是相同（Using the default encoding, the form of the literal string must be the same as the byte string）
                else:
                    source += b"["
                    for elem in data:
                        source = cls.traverse_PRClipboard_Adobe_Text_Engine_v2(source, elem)
                    source += b" ]"
        else:
            if isinstance(data, bytes):
                source += b"(%s)" %data
            elif isinstance(data, str):
                source += b"/" + data.encode()
            elif isinstance(data, bool):
                source += str(data).lower().encode()
            elif isinstance(data, int):
                source += str(data).encode()
            elif isinstance(data, float):
                data_norm: str = "0.0" if data == 0 else str(data).replace("0.", ".") if data > -1 and data < 1 else str(data)
                source += data_norm.encode()
            else:
                source += b"(%s)" %(data.encode())
        return source
    
    @classmethod
    def restore_PRClipboard_Adobe_Text_Engine_v2(cls, data: dict[str, Any]) -> bytes:
        '''
        将从PR文本框中复制到剪贴板中的内容中格式名称为“Adobe Text Engine 2.0”的文本解析成的Python字典还原成原始字节字符串。<br>Transform a Python dictionary parsed from the text with format name "Adobe Text Engine 2.0" in the content copied from a PR textbox into the raw byte string.
        
        如果这个字典曾经被json序列化过，那么需要处理字节串。只需要识别开头是“b"”以及结尾是“"”的字符串即可。<br>If this dictionary has been JSON serialized once, then the user should deal with the byte strings. Judge whether this string starts with 'b"' and ends with '"'.
        
        :param data: 格式名称为“Adobe Text Engine 2.0”的PR剪贴板的Json数据。<br>Json data from a PR clipboard with format name "Adobe Text Engine 2.0".
        :type data: dict[str, Any]
        :return: 原始字节字符串。<br>Raw byte string.
        :rtype: bytes
        '''
        source: bytes = cls.traverse_PRClipboard_Adobe_Text_Engine_v2(b"", data)[3:-3] #原始数据不带开头和结尾的管道符（The raw data don't have the starting and ending pipes）
        return source
    
    #准备一些编码转换方法（Prepare some encoding transformation methods）
    @classmethod
    def decodePSText(cls, b: bytes) -> str:
        '''
        解析一段PS文本。<br>Resolve a "Photoshop Text".
        
        :param b: 在复制一段Premiere Pro的文本框中的文本时，在剪贴板中进行重编码的文本内容。<br>The encoded text in the clipboard after the user copies a piece of text from a textbox in Premiere Pro.
        :type b: bytes
        :return: 解码后的原始文本。<be>The original text after decoding.
        :rtype: str
        '''
        return b.replace(b"\\\\", b"\\").replace(rb"\(", b"(").replace(rb"\)", b")").decode("utf-16")
    
    @classmethod
    def unicode2PSText(cls, s: str) -> bytes:
        '''
        将一段unicode编码的字符串转换成PS文本格式的剪贴板数据中的字节字符串。<br>Convert a unicode-encoded string into a byte string in clipboard data in "Photoshop Text" format.
        
        :param s: 字符串。具有人类可读性。<br>A human-readable string.
        :type s: str
        :return: 适用于PS文本格式的剪贴板数据中的字节字符串。<br>A byte string that can be used in the clipboard data in "Photoshop Text" format.
        :rtype: bytes
        '''
        return b"\xfe\xff" + s.encode("utf-16-be").replace(b"\\", b"\\\\").replace(b"(", rb"\(").replace(b")", rb"\)")

#第二部分：随机元素序列处理（Part 2: Random element sequence handling）
class Mutation(TypedDict): #仅用于类型注释（Only used for type annotation）
    '''
    一个突变选项。<br>A mutation option.
    '''
    round: NotRequired[int] #回合数（Round number）
    time: NotRequired[str] #时间字符串（Time string）
    option: Option #选项数据（Option data）

class Option(TypedDict): #仅用于类型注释（Only used for type annotation）
    '''
    选择界面中的选项。<br>An option in a selection screen.
    '''
    tier: NotRequired[str] #在25.09版本，斗魂竞技场引入了萨科荣誉嘉宾，它会使得同一个强化符文选择界面中的位阶不同。当该字段未指定时，使用默认位阶。需要注意，对于一个子选项而言，如果未指定其位阶，则沿用父选项的位阶（GoH Shaco was introduced in Patch 25.09, who makes the tier in the same selection screen different. When this field isn't specified, the default tier is used. Note that for a child option, if its tier isn't specified, then it inherits its parent option's tier）
    id: str #选项识别码（Option identifier）
    modifierId: NotRequired[str] #强化符文修饰（Augment modifier）
    upgrade: NotRequired[bool] #是否是升级选项。适用于26.09版本之后的斗魂竞技场（Whether this option is an upgrade. Applies to Arena after Patch 26.09）
    level: NotRequired[int] #强化符文等级。适用于26.09版本之后的斗魂竞技场（Augment level. Applies to Arena after Patch 26.09）
    isMaxLevel: NotRequired[bool] #选项已达到最大等级。适用于26.09版本之后的斗魂竞技场（Whether the option has reached the max level. Applies to Arena after Patch 26.09）
    isAbilityAugment: NotRequired[bool] #是否是技能强化符文。适用于26.10版本之后的海克斯大乱斗（Whether this option is an ability augment. Applies to ARAM: Mayhem after Patch 26.10）
    spellId: NotRequired[str] #强化技能代码。适用于26.10版本之后的海克斯大乱斗（Augmented spell id. Applies to ARAM: Mayhem after Patch 26.10）
    picked: NotRequired[bool] #是否选择该选项。同一个选择界面中只能选择一个选项（Whether this option is picked. Only one option can be picked in the same selection screen）
    rerolled: NotRequired[bool] #是否重随过该栏位。适用于海克斯大乱斗和25.09版本之后的斗魂竞技场（Whether this slot is rerolled. Applies to ARAM: Mayhem and Arena after Patch 25.09）
    value: NotRequired[float] #该选项的取值。适用于属性锻造器（The value of this option. Applies to stat anvil）
    derivation: NotRequired[list["Option"]] #该选项质变后的选项。适用于两个随机碎片和质变强化符文。注意，质变是可以套娃的（Options transmuted from this option. Applies to Two Random Shards and transmute augments. Note that transmutation may be nested）
    mutation: NotRequired[list[Mutation]] #该选项的突变历史。适用于斗魂竞技场（Mutation history of this option. Applies to Arena）
    reroll: NotRequired[int] #该选项的剩余重随次数。适用于海克斯大乱斗和25.09版本之后的斗魂竞技场。当该字段未指定时，使用默认重随次数（The remaining reroll times of this option. Applies to ARAM: Mayhem and Arena after Patch 25.09. When this field isn't specified, the default reroll count is used）

class Selection(TypedDict): #仅用于类型注释（Only used for type annotation）
    '''
    一次选择。<br>A selection.
    '''
    action: str #该选择界面的动作（The action of this selection screen）
    tier: NotRequired[str] #该选择界面的位阶。当该字段未指定时，必须在`selections`字段下的每个选项中指定位阶（The tier of this selection screen. When this field isn't specified, each option under the `selections` field must specify a tier）
    selections: list[Option] #该选择界面的所有选项（All options in this selection screen）
    rerolled: NotRequired[bool] #是否重随过该选择界面。适用于25.09版本之前的斗魂竞技场。当该字段未指定时，必须在`selections`字段下的每个选项中指定是否重随过（Whether this selection screen is rerolled. Applies to Arena before Patch 25.09. When this field isn't specified, each option under the `selections` field must specify whether it's rerolled）
    reroll: NotRequired[int] #该选择界面的剩余重随次数。适用于25.09版本之前的斗魂竞技场。当该字段未指定时，必须在`selections`字段下的每个选项中指定重随次数（The remaining reroll times of this selection screen. Applies to Arena before Patch 25.09. When this field isn't specified, each option under the `selections` field must specify a reroll count）
    source: str #唤起选择界面的来源。可为任意字符串（Source that invokes this selection screen. Can be any string）

def isMutation(mutation: Any) -> tuple[bool, str]:
    '''
    判断一个对象是不是一段突变信息。<br>Judge whether an object is a piece of mutation information.
    
    这个函数只做格式检查，不做逻辑检查。<br>This function only checks the format, not the logic.
    
    :param option: 突变数据。<br>Mutation data.
    :type option: Any
    :return: 一个二元组。<br>A two-tuple.
    
        - 突变信息是否合法。<br>Whether the mutation is legal.
        - 消息。<br>Message.
    :rtype: tuple[bool, str]
    '''
    if not isinstance(mutation, dict):
        return (False, "突变数据类型错误。\nInvalid mutation data type.")
    if not "round" in mutation and not "time" in mutation or "round" in mutation and "time" in mutation:
        return (False, "回合字段和时间字段只能同时有一个。\nThere should be either a round field or a time field.")
    if "round" in mutation and not isinstance(mutation["round"], int):
        return (False, "突变回合取值类型错误。应为整数类型。实际收到%s。\nInvalid mutation round data type. Expected int, received %s." %(type(mutation["round"]).__name__, type(mutation["round"]).__name__))
    if "time" in mutation and not isinstance(mutation["time"], str):
        return (False, "突变时间类型错误。应为整数类型。实际收到%s。\nInvalid mutation time data type. Expected int, received %s." %(type(mutation["time"]).__name__, type(mutation["time"]).__name__))
    if not "option" in mutation:
        return (False, "突变信息缺少选项字段。\nMissing mutation option field.")
    is_option, message = isOption(mutation["option"])
    if not is_option:
        return (False, message)
    return (True, "")

def isOption(option: Any) -> tuple[bool, str]:
    '''
    判断一个对象是不是代表一个选择界面中的一个选项。<br>Judge whether an object represents an option in a selection screen.
    
    这个函数只做格式检查，不做逻辑检查。<br>This function only checks the format, not the logic.
    
    :param option: 选项数据。<br>Option data.
    :type option: Any
    :return: 一个二元组。<br>A two-tuple.
    
        - 选项记录是否合法。<br>Whether the option record is legal.
        - 消息。<br>Message.
    :rtype: tuple[bool, str]
    '''
    if not isinstance(option, dict):
        return (False, "选项类型错误。\nInvalid option data type.")
    if "tier" in option and not isinstance(option["tier"], (int, str)):
        return (False, "选项位阶类型错误。应为字符串或整数类型。实际收到%s。\nInvalid option tier data type. Expected str or int, received %s." %(type(option["tier"]).__name__, type(option["tier"]).__name__))
    if "reroll" in option:
        if not isinstance(option["reroll"], int):
            return (False, "选项剩余重随次数类型错误。应为整数类型。实际收到%s。\nInvalid option reroll data type. Expected int, received %s." %(type(option["reroll"]).__name__, type(option["reroll"]).__name__))
        elif option["reroll"] < 0:
            return (False, "选项剩余重随次数不能为负数。实际收到%d。\nInvalid option reroll data. Expected non-negative integer, received %d." %(option["reroll"], option["reroll"]))
    if not "id" in option:
        return (False, "选项缺少ID字段。\nMissing option ID field.")
    elif not isinstance(option["id"], str):
        return (False, "选项ID类型错误。应为字符串类型。实际收到%s。\nInvalid option ID data type. Expected str, received %s." %(type(option["id"]).__name__, type(option["id"]).__name__))
    # if not "upgrade" in option:
    #     return (False, "选项缺少是否升级字段。\nMissing option upgrade field.")
    if "upgrade" in option and not isinstance(option["upgrade"], bool):
        return (False, "选项升级状态类型错误。应为逻辑值。实际收到%s。\nInvalid option upgrade data type. Expected bool, received %s." %(type(option["upgrade"]).__name__, type(option["upgrade"]).__name__))
    # if not "level" in option:
    #     return (False, "选项缺少等级字段。\nMissing option level field.")
    if "level" in option and not isinstance(option["level"], int):
        return (False, "选项等级类型错误。应为整数。实际收到%s。\nInvalid option level data type. Expected int, received %s." %(type(option["level"]).__name__, type(option["level"]).__name__))
    # if not "isMaxLevel" in option:
    #     return (False, "选项缺少是否最大等级字段。\nMissing option isMaxLevel field.")
    if "isMaxLevel" in option and not isinstance(option["isMaxLevel"], int):
        return (False, "选项最大等级字段类型错误。应为逻辑值。实际收到%s。\nInvalid option isMaxLevel data type. Expected bool, received %s." %(type(option["isMaxLevel"]).__name__, type(option["isMaxLevel"]).__name__))
    # if not "isAbilityAugment" in option:
    #     return (False, "选项缺少是否技能重载字段。\nMissing option isAbilityAugment field.")
    if "isAbilityAugment" in option and not isinstance(option["isAbilityAugment"], bool):
        return (False, "选项技能重载状态类型错误。应为逻辑值。实际收到%s。\nInvalid option isAbilityAugment data type. Expected bool, received %s." %(type(option["isAbilityAugment"]).__name__, type(option["isAbilityAugment"]).__name__))
    # if not "spellId" in option:
    #     return (False, "选项缺少强化技能代码字段。\nMissing option spellId field.")
    if "spellId" in option and not isinstance(option["spellId"], str):
        return (False, "选项强化技能代码类型错误。应为逻辑值。实际收到%s。\nInvalid option spellId data type. Expected str, received %s." %(type(option["spellId"]).__name__, type(option["spellId"]).__name__))
    # if not "picked" in option:
    #     return (False, "选项缺少是否选择字段。\nMissing option picked field.")
    if "picked" in option and not isinstance(option["picked"], bool):
        return (False, "选项选择状态类型错误。应为逻辑值。实际收到%s。\nInvalid option picked data type. Expected bool, received %s." %(type(option["picked"]).__name__, type(option["picked"]).__name__))
    # if not "rerolled" in option:
    #     return (False, "选项缺少是否重随字段。\nMissing option rerolled field.")
    if "rerolled" in option and not isinstance(option["rerolled"], bool):
        return (False, "选项重随状态类型错误。应为逻辑值。实际收到%s。\nInvalid option rerolled data type. Expected bool, received %s." %(type(option["rerolled"]).__name__, type(option["rerolled"]).__name__))
    # if not "value" in option:
    #     return (False, "选项缺少取值字段。\nMissing option value field.")
    if "value" in option and not isinstance(option["value"], (int, float)):
        return (False, "选项取值类型错误。应为数值类型。实际收到%s。\nInvalid option value data type. Expected int or float, received %s." %(type(option["value"]).__name__, type(option["value"]).__name__))
    # if not "derivation" in option:
    #     return (False, "选项缺少派生字段。\nMissing option derivation field.")
    if "derivation" in option and not isinstance(option["derivation"], list):
        return (False, "选项派生类型错误。应为列表类型。实际收到%s。\nInvalid option derivation data type. Expected a list of Options, received %s." %(type(option["derivation"]).__name__, type(option["derivation"]).__name__))
    # if not "mutation" in option:
    #     return (False, "选项缺少突变字段。\nMissing option mutation field.")
    if "mutation" in option:
        if not isinstance(option["mutation"], list):
            return (False, "选项突变类型错误。应为列表类型。实际收到%s。\nInvalid option mutation data type. Expected a list of Options, received %s." %(type(option["mutation"]).__name__, type(option["mutation"]).__name__))
        else:
            for mutation in option["mutation"]:
                is_mutation, message = isMutation(mutation)
                if not is_mutation:
                    return (False, message)
    return (True, "")

def isSelection(selection: Any) -> tuple[bool, str]:
    '''
    判断一个对象是不是代表一个选择界面。<br>Judge whether an object represents a selection screen.
    
    这个函数只做格式检查，不做逻辑检查。<br>This function only checks the format, not the logic.
    
    :param selection: 选择界面数据。<br>Selection screen data.
    :type selection: Any
    :return: 一个二元组。<br>A two-tuple.
    
        - 选择记录是否合法。<br>Whether the selection record is legal.
        - 消息。<br>Message.
    :rtype: tuple[bool, str]
    '''
    if not isinstance(selection, dict):
        return (False, "选择界面类型错误。\nInvalid selection screen data type.")
    if not "selections" in selection:
        return (False, "选择界面缺少选项字段。\nMissing selection screen selection field.")
    elif not isinstance(selection["selections"], list):
        return (False, "选择界面选项类型错误。应为列表类型。实际收到%s。\nInvalid selection screen selection data type. Expected list, received %s." %(type(selection["selections"]).__name__, type(selection["selections"]).__name__))
    else:
        invalid_value_struct: dict[int, str] = {} #存储格式不正确的值。键是格式不正确的元素的下标，值是报错信息（Store the index of the values with invalid format. Each key is the index of the invalid element, and each value is the error message）
        for i, value in enumerate(selection["selections"]):
            isOptionFormat, message = isOption(value)
            if not isOptionFormat:
                invalid_value_struct[i] = message
        if len(invalid_value_struct) > 0:
            message: str = ""
            if len(invalid_value_struct) > 0:
                message += "格式不正确的选项：\nInvalid options:\n"
                for i, err_msg in invalid_value_struct.items():
                    message += f"  - [{i}] {err_msg}\n"
            return (False, message)
    if selection.get("tier") is None and any(map(lambda x: x.get("tier") is None, selection["selections"])):
        return (False, "选择界面缺少位阶字段，且选项中也缺少位阶字段。\nMissing selection screen tier field, and missing option tier field as well.")
    # if selection.get("rerolled") is None and any(map(lambda x: x.get("rerolled") is None, selection["selections"])):
    #     return (False, "选择界面缺少是否重随字段，且选项中也缺少是否重随字段。\nMissing selection screen rerolled field, and missing option rerolled field as well.")
    # if selection.get("reroll") is None and any(map(lambda x: x.get("reroll") is None, selection["selections"])):
    #     return (False, "选择界面缺少剩余重随次数字段，且选项中也缺少剩余重随次数字段。\nMissing selection screen remaining reroll field, and missing option remaining reroll field as well.")
    if "action" in selection and not selection["action"] in {"supply", "reroll", "select"}:
        return (False, '选择界面动作字段值错误。应为“供应”“重随”和“选择”之一。实际收到%s。\nInvalid selection screen action field value. Expected one of "supply", "reroll" and "select", received %s.' %(selection["action"], selection["action"]))
    if "tier" in selection and not isinstance(selection["tier"], (int, str)):
        return (False, "选择界面位阶类型错误。应为字符串或整数类型。实际收到%s。\nInvalid selection screen tier data type. Expected str or int, received %s." %(type(selection["tier"]).__name__, type(selection["tier"]).__name__))
    if "rerolled" in selection and not isinstance(selection["rerolled"], bool):
        return (False, "选择界面是否重随字段类型错误。应为逻辑值。实际收到%s。\nInvalid selection screen rerolled data type. Expected bool, received %s." %(type(selection["rerolled"]).__name__, type(selection["rerolled"]).__name__))
    if "reroll" in selection and not isinstance(selection["reroll"], int):
        return (False, "选择界面剩余重随次数类型错误。应为整数类型。实际收到%s。\nInvalid selection screen remaining reroll data type. Expected int, received %s." %(type(selection["reroll"]).__name__, type(selection["reroll"]).__name__))
    if not "source" in selection:
        return (False, "选择界面缺少来源字段。\nMissing selection screen source field.")
    elif not isinstance(selection["source"], str):
        return (False, "选择界面来源类型错误。应为字符串类型。实际收到%s。\nInvalid selection screen source data type. Expected str, received %s." %(type(selection["source"]).__name__, type(selection["source"]).__name__))
    return (True, "")

class Patch:
    def __init__(self, *parts: Iterable[int | str]): #初始化版本对象（Initializes the patch object）
        '''
        版本类的构造函数。<br>The constructor of `Patch` class.
        
        :param *parts: 一个由正整数组成的可迭代对象，或者是一个仅由整数和英文句点组成的版本号字符串。<br>An iterable object composed of only positive integers or a version string composed of only digital characters and English dots.
        :type *parts: Iterable[int] | str
        '''
        numbers: list[int] = []
        if len(parts) == 1 and isinstance(parts[0], str):
            if parts[0] == "latest":
                numbers = [99, 97] #正式服版本总是视为99.97版本（Latest version is always considered as Patch 99.97）
            elif parts[0] == "pbe":
                numbers = [99, 98] #测试服版本总是视为99.98版本（PBE version is always considered as Patch 99.98）
            else:
                tmp = parts[0].split(".")
                try:
                    numbers = list(map(int, tmp))
                except ValueError:
                    raise ValueError("All parts must be non-negative integers.")
        else:
            for part in parts:
                if isinstance(part, int) and part >= 0:
                    numbers.append(part)
                else:
                    raise ValueError("All parts must be non-negative integers.")
        self.parts: tuple[int, ...] = tuple(numbers)
        
    def __hash__(self) -> int: #使本类成为可哈希类型（Make this class hashable）
        return hash(self.parts)
        
    def __str__(self) -> str: #生成版本字符串（Generate the patch string）
        if self.parts == (99, 97):
            return "latest"
        elif self.parts == (99, 98):
            return "pbe"
        else:
            return ".".join(str(part) for part in self.parts)

    def __repr__(self) -> str: #自我描述（Self description）
        return f'Patch({", ".join(str(part) for part in self.parts)})'

    def __eq__(self, other: Any) -> bool: #重载等号（Overloads the equal sign）
        if not isinstance(other, Patch):
            return False
        return self.parts == other.parts

    def __lt__(self, other: Any) -> bool: #重载小于号（Overloads the less-than sign）
        if not isinstance(other, Patch):
            return NotImplemented
        
        for i in range(max(len(self.parts), len(other.parts))):
            self_part: int = self.parts[i] if i < len(self.parts) else 0
            other_part: int = other.parts[i] if i < len(other.parts) else 0
            if self_part < other_part:
                return True
            elif self_part > other_part:
                return False
        
        return False

    def __gt__(self, other: Any) -> bool: #重载大于号（Overloads the greater-than sign）
        if not isinstance(other, Patch):
            return NotImplemented
        return not (self < other or self == other)

    def __le__(self, other: Any) -> bool: #重载小于等于号（Overloads the less-than-or-equal-to sign）
        if not isinstance(other, Patch):
            return NotImplemented
        return self < other or self == other

    def __ge__(self, other: Any) -> bool: #重载大于等于号（Overloads the greater-than-or-equal-to sign）
        if not isinstance(other, Patch):
            return NotImplemented
        return self > other or self == other

    def __ne__(self, other: Any) -> bool: #重载不等号（Overloads the not-equal-to sign）
        if not isinstance(other, Patch):
            return NotImplemented
        return not self == other
    
    @staticmethod
    def sort(patchList: list[Patch]) -> list[Patch]: #利用插入排序算法对版本列表进行升序排列（Sorts a patch list through the insertion sort algorithm）
        '''
        对版本列表进行升序排列。<br>Sort a list of `Patch` objects in ascending order.
        
        :param patchList: 由版本对象组成的列表。<br>A list of `Patch` objects.
        :type patchList: list[Patch]
        :return: 排序后的版本对象列表。<br>An ordered list of `Patch` objects.
        :rtype: list[Patch]
        '''
        if isinstance(patchList, list) and all(map(lambda x: isinstance(x, Patch), patchList)):
            patchList = patchList[:]
            for i in range(1, len(patchList)):
                tmp = patchList[i] #将第i个元素临时存储（Temporarily stores the i-th element of `patchList`）
                j = i - 1
                while j >= 0 and tmp < patchList[j]: #如果检测到第i个元素比第(j = i - 1)个元素小，就要逐渐减小j，直到找到一个j，使得第j个元素小于第i个元素，此时第j + 1个元素仍然大于第i个元素。把j + 1及以后的元素右移，空出的位置再插入第i个元素（1f an i-th element is detected to be less than the j-th element, namely the (i - 1)th element, then the program decrements j until it finds a j such that the j-th element is less than the i-th element, while the (j + 1)-th element is still greater than the i-the element. Then, shift all elements between the current j-th and i-th elements and insert the i-th elements into the empty space）
                    patchList[j + 1] = patchList[j]
                    j -= 1
                patchList[j + 1] = tmp
            return patchList
        else:
            raise TypeError("The parameter patchList must be a list of Patch objects.")
    
    @staticmethod
    def isPatch(s: str) -> bool:
        '''
        判断一个字符串是不是版本号。<br>Judge whether a string is a version number.
        
        :param s: 任意字符串。<br>Any string.
        :type s: str
        :return: 字符串是不是版本号。<br>Whether a string is a version number.
        :rtype: bool
        '''
        pVersion: re.Pattern[str] = re.compile(r"\d+(\.\d+)+")
        return bool(pVersion.fullmatch(s))

def FindPostPatch(patch: Patch, patchList: list[Patch], include: bool = False, verbose: bool = False) -> str: #二分查找某个版本号在CommunityDragon数据库的后一个版本（Binary search for the successive patch of a given patch in the patch list archived in CommunityDragon database）
    '''
    从一个版本对象列表中找到某个版本的后继版本。<br>Find a patch's successive patch among a list.
    
    :param patch: 要寻找的版本对象。可不存在于版本列表中。<br>A `Patch` object to query. It doesn't have to be in `patchList`.
    :type patch: Patch
    :param patchList: 参考版本对象列表。必须是以升序排列的。<br>A reference list of `Patch` object. Must be in ascending order.
    :type patchList: list[Patch]
    :param include: 在遇到相同的版本时，是否返回。默认为假。<br>When a same patch is encountered, whether to return it. False by default.
    :type include: bool
    :param verbose: 是否输出提示。默认为假。<br>Whether to output prompts. False by default.
    :type verbose: bool
    :return: 待寻找的版本对象的后继版本字符串。<br>A string of the successive patch of the queried `Patch` object.
    :rtype: str
    '''
    leftIndex: int = 0
    rightIndex: int = len(patchList) - 1
    count: int = 0 #函数调试阶段的保护机制（A protecion mechanism during rebugging this function）
    while leftIndex < rightIndex:
        mid: int = (leftIndex + rightIndex) // 2
        # print("[" + str(count) + "]", leftIndex, mid, rightIndex)
        count += 1
        if patchList[mid] > patch:
            rightIndex = mid - 1
        elif patchList[mid] < patch:
            leftIndex = mid + 1
        else:
            if include:
                return str(patchList[mid])
            else:
                leftIndex = mid + 1
        if count >= 15:
            print("程序即将进入死循环！请检查算法！\nThe program is stepping into a dead loop! Please check the algorithm!")
            return "NaN"
    if patchList[leftIndex] > patch:
        return str(patchList[leftIndex])
    else:
        if verbose:
            print("后继版本不存在。将返回测试版本。\nThe successive version doesn't exist. Public Beta version will be returned.")
        return "pbe"

def FindPrevPatch(patch: Patch, patchList: list[Patch], include: bool = False, verbose: bool = False) -> str: #二分查找某个版本号在CommunityDragon数据库的前一个版本（Binary search for the precedent patch of a given patch in the patch list archived in CommunityDragon database）
    '''
    从一个版本对象列表中找到某个版本的前驱版本。<br>Find a patch's predecessive patch among a list.
    
    :param patch: 要寻找的版本对象。可不存在于版本列表中。<br>A `Patch` object to query. It doesn't have to be in `patchList`.
    :type patch: Patch
    :param patchList: 参考版本对象列表。必须是以升序排列的。<br>A reference list of `Patch` object. Must be in ascending order.
    :type patchList: list[Patch]
    :param include: 在遇到相同的版本时，是否返回。默认为假。<br>When a same patch is encountered, whether to return it. False by default.
    :type include: bool
    :param verbose: 是否输出提示。默认为假。<br>Whether to output prompts. False by default.
    :type verbose: bool
    :return: 待寻找的版本对象的前驱版本字符串。<br>A string of the predecessive patch of the queried `Patch` object.
    :rtype: str
    '''
    leftIndex: int = 0
    rightIndex: int = len(patchList) - 1
    count: int = 0 #函数调试阶段的保护机制（A protecion mechanism during rebugging this function）
    while leftIndex < rightIndex:
        count += 1
        mid = (leftIndex + rightIndex) // 2
        # print("[" + str(count) + "]", leftIndex, mid, rightIndex)
        if patchList[mid] > patch:
            rightIndex = mid - 1
        elif patchList[mid] < patch:
            leftIndex = mid + 1
        else:
            if include:
                return str(patchList[mid])
            else:
                rightIndex = mid - 1
        if count >= 15:
            print("程序即将进入死循环！请检查算法！\nThe program is stepping into a dead loop! Please check the algorithm!")
            return "NaN"
    if patchList[rightIndex] < patch:
        return str(patchList[rightIndex])
    else:
        if verbose:
            print("前驱版本不存在。\nThe predecessor version doesn't exit.")
        return "0.0"

class OptionTreeUtils:
    '''
    选项树方法集。声明树的一些标准方法。<br>Option tree method set. It declares some standard methods of a tree.
    
    该类没有任何实例属性。该类只收集一些方法。所有方法都是类方法，可直接引用该类调用。<br>This class doesn't have any instance attributes. The class serves merely as a collection of methods. All of these methods are class methods and can be invoked by referencing the class directly.
    '''
    @classmethod
    def preorder_traverse(cls, node: Option, path: tuple[int, ...] = tuple()) -> Iterator[tuple[tuple[int, ...], Option]]: #由DeepSeek V4.1-Flash-1017模型生成（Generated by DeepSeek V4.1-Flash-1017 model）
        '''
        对一棵选项树执行前序遍历，即从根结点逐渐遍历到叶节点。<br>Perform a pre-order traversal on an option tree, namely traverse from the root node to leaf nodes.
        
        :param node: 选项根结点。<br>Root option node.
        :type node: Option
        :param path: 通向当前结点的路径。默认为空元组，表示根结点。<br>Path to the current node. The default value is an empty tuple, which means the root node.
        :type path: tuple[int, ...]
        :return: 前序遍历过程中由路径和选项的引用组成的二元组的迭代器。<br>An iterator of two-tuples composed of the path and a reference to the option during a pre-order traversal.
        :rtype: Iterator[tuple[tuple[int, ...], Option]]
        '''
        yield (path, node)
        for i, child in enumerate(node.get("derivation", [])):
            yield from cls.preorder_traverse(child, (*path, i))
    
    @classmethod
    def postorder_traverse(cls, node: Option, path: tuple[int, ...] = tuple()) -> Iterator[tuple[tuple[int, ...], Option]]:
        '''
        对一棵选项树执行后序遍历，即从叶节点逐渐遍历到根结点。<br>Perform a post-order traversal on an option tree, namely traverse from leaf nodes to the root node.
        
        :param node: 选项根结点。<br>Root option node.
        :type node: Option
        :param path: 通向当前结点的路径。默认为空元组，表示根结点。<br>Path to the current node. The default value is an empty tuple, which means the root node.
        :type path: tuple[int, ...]
        :return: 后序遍历过程中由路径和选项的引用组成的二元组的迭代器。<br>An iterator of two-tuples composed of the path and a reference to the option during a post-order traversal.
        :rtype: Iterator[tuple[tuple[int, ...], Option]]
        '''
        for i, child in enumerate(node.get("derivation", [])):
            yield from cls.postorder_traverse(child, (*path, i))
        yield (path, node)
    
    @classmethod
    def levelorder_traverse(cls, node: Option, path: tuple[int, ...] = tuple()) -> Iterator[tuple[tuple[int, ...], Option]]:
        '''
        对一棵选项树执行层序遍历。<br>Perform a level-order traversal on an option tree.
        
        :param node: 选项根结点。<br>Root option node.
        :type node: Option
        :param path: 通向当前结点的路径。默认为空元组，表示根结点。<br>Path to the current node. The default value is an empty tuple, which means the root node.
        :type path: tuple[int, ...]
        :return: 层序遍历过程中由路径和选项的引用组成的二元组的迭代器。<br>An iterator of two-tuples composed of the path and a reference to the option during a level-order traversal.
        :rtype: Iterator[tuple[tuple[int, ...], Option]]
        '''
        queue: deque[tuple[tuple[int, ...], Option]] = deque([(path, node)]) #根据DeepSeek的建议，将列表改成双端队列（Change from `list` to `dequeue` according to DeepSeek's advice）
        while len(queue) > 0:
            path_tmp, node_tmp = queue.popleft()
            yield (path_tmp, node_tmp)
            for i, child in enumerate(node_tmp.get("derivation", [])):
                queue.append(((*path, i), child))
    
    @classmethod
    def leaf_traverse(cls, node: Option, path: tuple[int, ...] = tuple()) -> Iterator[tuple[tuple[int, ...], Option]]: #由DeepSeek V4.1-Flash-1017模型生成（Generated by DeepSeek V4.1-Flash-1017 model）
        '''
        遍历一棵选项树中的所有叶结点。遵循前序遍历的顺序。<br>Traverse all leaf nodes in an option tree. Follow the order of pre-order traversal.
        
        :param node: 选项根结点。<br>Root option node.
        :type node: Option
        :param path: 通向当前结点的路径。默认为空元组，表示根结点。<br>Path to the current node. The default value is an empty tuple, which means the root node.
        :type path: tuple[int, ...]
        :return: 前序遍历过程中由叶结点的路径和选项的引用组成的二元组的迭代器。<br>An iterator of two-tuples composed of the path and a reference to the leaf option during a pre-order traversal.
        :rtype: Iterator[tuple[tuple[int, ...], Option]]
        '''
        for path_tmp, node_tmp in cls.preorder_traverse(node, path):
            if len(node_tmp.get("derivation", [])) == 0:
                yield (path_tmp, node_tmp)
    
    @classmethod
    def get_tier(cls, node: Option, path: tuple[int, ...], selection_tier: Optional[str] = None) -> str:
        '''
        获取选项树中某个结点的位阶。<br>Get the tier of a node in an option tree.
        
        如果一个结点有独特的位阶，则返回该位阶。否则，返回其最近一个有独特位阶的父节点的位阶。如果没有任何父节点有独特位阶，则返回选择界面位阶。<br>If a node has a unique tier, return that tier. Otherwise, return the tier of its nearest parent node with a unique tier. If no parent node has a unique tier, return the selection screen tier.
        
        选择界面位阶不得与任意选项位阶同时为空，否则会引发值错误。<br>The selection screen tier mustn't be sychronously None with any option tier, otherwise a ValueError will be raised.
        
        :param node: 选项根结点。<br>Root option node.
        :type node: Option
        :param path: 通向结点的路径。<br>Path to the node.
        :type path: tuple[int, ...]
        :return: 结点的位阶。返回的是内部表示。<br>The tier of the node. The internal representation is returned.
        :rtype: str
        '''
        node_ptr: Option = node
        tier: Optional[str] = node_ptr.get("tier", selection_tier)
        for i in path:
            if "derivation" in node_ptr:
                node_ptr = node_ptr["derivation"][i]
                if "tier" in node_ptr:
                    tier = node_ptr["tier"]
            else:
                raise ValueError("Path not found.")
        if tier is None:
            raise ValueError("Both selection screen tier and option tier are None.")
        return tier
    
    @classmethod
    def height(cls, node: Option) -> int: #由DeepSeek V4.1-Flash-1017模型生成（Generated by DeepSeek V4.1-Flash-1017 model）
        '''
        返回一棵选项树的高度。<br>Return the height of the option tree.
        
        树的高度定义为从根结点遍历到所有子结点所遍历的结点数量的最大值。<br>The height of a tree is defined as the maximum number of nodes traversed from the root node to all leaf nodes.
        
        :param node: 选项根节点。<br>Root option node.
        :type node: Option
        :return: 选项树的高度。<br>The height of the option tree.
        :rtype: int
        '''
        children: list[Option] = node.get("derivation", [])
        if len(children) == 0:
            return 1
        return 1 + max(cls.height(child) for child in children)
    
    @classmethod
    def width(cls, node: Option) -> int: #由DeepSeek V4.1-Flash-1017模型生成（Generated by DeepSeek V4.1-Flash-1017 model）
        '''
        返回一棵选项树的宽度。<br>Return the width of an option tree.
        
        树的宽度定义为各层结点个数的最大值。<br>The width of a tree is defined as the maximum number of nodes of each level.
        
        :param node: 选项根节点。<br>Root option node.
        :type node: Option
        :return: 选项树的宽度。<br>The width of the option tree.
        :rtype: int
        '''
        max_width: int = 0
        queue: deque[Option] = deque([node]) #采用层序遍历的思想来计算宽度（Use level-order traversal to calculate the width）
        while len(queue) > 0:
            level_size: int = len(queue)
            if level_size > max_width:
                max_width = level_size
            for _ in range(level_size): #每次只弹出当前层级的结点，只添加这些结点的子结点（For each loop, only nodes of the current level are popped, and only these nodes' subnodes are appended）
                node_tmp: Option = queue.popleft()
                queue.extend(node_tmp.get("derivation", []))
        return max_width
    
    @classmethod
    def height_bfs(cls, node: Option) -> int: #模仿宽度方法的骨架写成（Imitate the skeleton of `width` method）
        '''
        返回一棵选项树的高度。<br>Return the height of the option tree.
        
        树的高度定义为从根结点遍历到所有子结点所遍历的结点数量的最大值。<br>The height of a tree is defined as the maximum number of nodes traversed from the root node to all leaf nodes.
        
        :param node: 选项根节点。<br>Root option node.
        :type node: Option
        :return: 选项树的高度。<br>The height of the option tree.
        :rtype: int
        '''
        height: int = 0
        queue: deque[Option] = deque([node]) #采用层序遍历的思想来计算高度（Use level-order traversal to calculate the height）
        while len(queue) > 0:
            level_size: int = len(queue)
            height += 1
            for _ in range(level_size): #每次只弹出当前层级的结点，只添加这些结点的子结点（For each loop, only nodes of the current level are popped, and only these nodes' subnodes are appended）
                node_tmp: Option = queue.popleft()
                queue.extend(node_tmp.get("derivation", []))
        return height

Locale = Literal["en_US", "zh_CN"] #定义语言文化代码的枚举类型（Define the enumeration type of locale）
Stringtable = dict[str, dict[Locale, str]] #定义字符串常量池类型（Define the stringtable type）

def aEval(s: str) -> float:
    '''
    返回一个算术表达式的值。<br>Return the value of an arithmetic expression.
    
    :param s: 算术表达式。<br>An arithmetic expression.
    
        这个算术表达式可以不必严格符合Python语法。用户可以照常使用花括号、中括号、乘号和除号等字符。<br>This expression doesn't have to comply with Python syntax. Curly brackets, braces, multiply sign and divide sign are allowed.
        
        但是，用户必须使用“mod”而不是百分号来执行取模运算。<br>However, users must use "mod" instead of the percent sign to perform a modulo operation.
    :type s: str
    :return: 算术表达式的值。<br>The value of the arithmetic expression.
    '''
    expr: str = s.replace("{", "(").replace("}", ")").replace("[", "(").replace("]", ")").replace("×", "*").replace("÷", "/").replace("%", " * 0.01").replace("mod", "%")
    return eval(expr)

class TimelineParser:
    #准备正则表达式，作为常量类属性（Prepare regular expressions as constant class attributes）
    ##选择界面（Selection screen）
    _sFloat: str = r"-?\d*\.\d+"
    _sInteger: str = r"-?\d+"
    _sNumber: str = f"(?:(?:{_sFloat})|(?:{_sInteger}))"
    _sExpression: str = rf"(?:\s*(?:{_sNumber}|[+\-*/%×÷\[\]{{}}]|mod)\s*)+" #因为表达式的圆括号会和取值两边的圆括号冲突，所以表达式里不能带有圆括号。也就是说，用户如果想要表达圆括号的语义，需要输入方括号或者花括号（Because parentheses in an expression conflicts with the parentheses enclosing the value, the expression can't have parentheses in it. So, if the user wants to express the meaning of a parenthesis, use braces or curly brackets instead）
    NAME_CHAR_MIDDLE_ZH: str = r"[^（）]" #既然括号是用于分隔语境的，那么这种情况下括号可被视为一个元字符。这要求名称中不出现元字符。这是十分合理的（Since the Chinese parentheses are used to separate context - capture groups, in this case they can be considered as metacharacters. This requires metacharacters not to appear in a name, which is very reasonable）
    NAME_CHAR_SIDE_ZH: str = r"[^（） ]" #因为空格作为分隔符，所以规定名称不能以空格作为首尾字符（Since spaces are used as delimiters, names aren't permitted to begin or end with a space）
    NAME_CHAR_ZH: str = f"(?:(?:{NAME_CHAR_SIDE_ZH}{NAME_CHAR_MIDDLE_ZH}*{NAME_CHAR_SIDE_ZH})|{NAME_CHAR_SIDE_ZH})" #在识别单个字符时，该字符不能是空格；在识别多个字符时，两边的字符不能是空格；将识别多个字符的正则表达式写在前面（When a single character is identified, it can't be a space; when multiple characters are identified, neither of side characters can be spaces; put the regular expression that identifies multiple characters in the front）
    NAME_CHAR_MIDDLE_EN: str = r"[^\(\)]"
    NAME_CHAR_SIDE_EN: str = r"[^\(\) ]"
    NAME_CHAR_EN: str = f"(?:(?:{NAME_CHAR_SIDE_EN}{NAME_CHAR_MIDDLE_EN}*{NAME_CHAR_SIDE_EN})|{NAME_CHAR_SIDE_EN})"
    TIER_ZH: str = "(?:白银阶|黄金阶|棱彩阶|0|1|2)"
    TIER_EN: str = "(?:silver|gold|prismatic|0|1|2)"
    REROLL_SYMBOL_ZH: str = "（↻）"
    REROLL_SYMBOL_EN: str = r"\(↻\)"
    SELECTION_ZH: str = rf"(?:（(?P<index>\d+(?:\-\d+)?)）)?\s*(?:（(?P<source>{NAME_CHAR_ZH})）)?\s*(?:（(?P<tier>{TIER_ZH})）)?\s*(?P<rerolled>{REROLL_SYMBOL_ZH})?\s*(?P<options>.*)" #用户输入时开头可以不必带上序号；来源设置成可选是因为强化符文不一定有来源，没有来源代表自动发放的（The user input doesn't have to start with an index; source is set optional because augments don't need to have a source; an augment without a source means it's automatically provided）
    SELECTION_EN: str = rf"(?:\((?P<index>\d+(?:\-\d+)?)\))?\s*(?:\((?P<source>{NAME_CHAR_EN})\))?\s*(?:\((?P<tier>{TIER_EN})\))?\s*(?P<rerolled>{REROLL_SYMBOL_EN})?\s*(?P<options>.*)"
    pSelectionZH: re.Pattern[str] = re.compile(SELECTION_ZH)
    pSelectionEN: re.Pattern[str] = re.compile(SELECTION_EN)
    ##选项（Option）
    HYPHEN_ZH: str = "—"
    HYPHEN_EN: str = "-"
    LEVEL_ZH: str = r"(?:\d+级)" #{244fddd6cf}
    LEVEL_EN: str = r"(?:Lv\. \d+)"
    LEVEL_LABEL_ZH: str = r"(?:(?P<level>\d+)级)"
    LEVEL_LABEL_EN: str = r"(?:lv\. (?P<level>\d+))" #原始字符串是首字母大写，这里不区分大小写（The original string is capitalized. Here case isn't sensitive）
    MAXLEVEL_SYMBOL_ZH: str = "（最大）" #{06c736ad6e}
    MAXLEVEL_SYMBOL_EN: str = r"\(max\)"
    OPTION_NAME_ZH: str = rf"(?:{NAME_CHAR_ZH}(?:\s+{LEVEL_ZH})?\s*(?:{MAXLEVEL_SYMBOL_ZH})?)"
    OPTION_NAME_EN: str = rf"(?:{NAME_CHAR_EN}(?:\s+{LEVEL_EN})?\s*(?:{MAXLEVEL_SYMBOL_EN})?)"
    OPTION_NAME_LABEL_ZH: str = rf"(?:(?P<name>{NAME_CHAR_ZH})(?:\s+{LEVEL_LABEL_ZH})?\s*(?P<maxlevel>{MAXLEVEL_SYMBOL_ZH})?)" #game_ping_[augment]_default
    OPTION_NAME_LABEL_EN: str = rf"(?:(?P<name>{NAME_CHAR_EN})(?:\s+{LEVEL_LABEL_EN})?\s*(?P<maxlevel>{MAXLEVEL_SYMBOL_EN})?)"
    PICKED_SYMBOL_ZH: str = "（√）"
    PICKED_SYMBOL_EN: str = r"\(√\)"
    MUTATE_SYMBOL_ZH: str = "⇒"
    MUTATE_SYMBOL_EN: str = "=>"
    MUTATE_TIME_ZH: str = r"(?:（(?:(?:\d+:\d+)|\d+)）)"
    MUTATE_TIME_EN: str = r"(?:\((?:(?:\d+:\d+)|\d+)\))"
    MUTATE_TIME_LABEL_ZH: str = r"(?:（(?:(?P<time>\d+:\d+)|(?P<round>\d+))）)?"
    MUTATE_TIME_LABEL_EN: str = r"(?:\((?:(?P<time>\d+:\d+)|(?P<round>\d+))\))?"
    MUTATION_ZH: str = rf"\s*{MUTATE_SYMBOL_ZH}\s*{TIER_ZH}{HYPHEN_ZH}{OPTION_NAME_ZH}\s*(?:{MUTATE_TIME_ZH})?"
    MUTATION_EN: str = rf"\s*{MUTATE_SYMBOL_EN}\s*{TIER_EN}{HYPHEN_EN}{OPTION_NAME_EN}\s*(?:{MUTATE_TIME_EN})?"
    MUTATION_LABEL_ZH: str = rf"\s*{MUTATE_SYMBOL_ZH}\s*(?P<tier>{TIER_ZH}){HYPHEN_ZH}{OPTION_NAME_LABEL_ZH}\s*(?:{MUTATE_TIME_LABEL_ZH})?"
    MUTATION_LABEL_EN: str = rf"\s*{MUTATE_SYMBOL_EN}\s*(?P<tier>{TIER_EN}){HYPHEN_EN}{OPTION_NAME_LABEL_EN}\s*(?:{MUTATE_TIME_LABEL_EN})?"
    pMutationZH: re.Pattern[str] = re.compile(MUTATION_LABEL_ZH)
    pMutationEN: re.Pattern[str] = re.compile(MUTATION_LABEL_EN)
    OPTION_ZH: str = rf"(?:{TIER_ZH}{HYPHEN_ZH})?{OPTION_NAME_ZH}\s*(?:（{_sExpression}）)?\s*(?:{REROLL_SYMBOL_ZH})?\s*(?:{PICKED_SYMBOL_ZH}(?:{MUTATION_ZH})*)?" #初步识别整个选项的部分（First, identify the whole option part）
    OPTION_EN: str = rf"(?:{TIER_EN}{HYPHEN_EN})?{OPTION_NAME_EN}\s*(?:（{_sExpression}）)?\s*(?:{REROLL_SYMBOL_EN})?\s*(?:{PICKED_SYMBOL_EN}(?:{MUTATION_EN})*)?"
    OPTION_LABEL_ZH: str = rf"(?:(?P<tier>{TIER_ZH}){HYPHEN_ZH})?{OPTION_NAME_LABEL_ZH}\s*(?:（(?P<value>{_sExpression})）)?\s*(?P<rerolled>{REROLL_SYMBOL_ZH})?\s*((?P<picked>{PICKED_SYMBOL_ZH})(?P<mutation>(?:{MUTATION_ZH})*))?"
    OPTION_LABEL_EN: str = rf"(?:(?P<tier>{TIER_EN}){HYPHEN_EN})?{OPTION_NAME_LABEL_EN}\s*(?:\((?P<value>{_sExpression})\))?\s*(?P<rerolled>{REROLL_SYMBOL_EN})?\s*((?P<picked>{PICKED_SYMBOL_EN})(?P<mutation>(?:{MUTATION_EN})*))?"
    pOptionZH: re.Pattern[str] = re.compile(OPTION_LABEL_ZH)
    pOptionEN: re.Pattern[str] = re.compile(OPTION_LABEL_EN)
    ##选项分隔（Option delimiter）
    SEPARATOR_ZH: str = "、"
    SEPARATOR_EN: str = ","
    TRANSFORM_SYMBOL_ZH: str = "→" #在属性锻造器中仅用于两个随机碎片（In stat anvils, it's only used for Two Random Shards）
    TRANSFORM_SYMBOL_EN: str = "->"
    AND_SYMBOL: str = r"\+"
    ##取值表达式计算结果小数位数（The number of decimal places of the calculation result of a value expression）
    DECIMAL_PLACE_COUNT: int = 6
    
    def __init__(self, dType: str, locale: Locale = "zh_CN", useInternalName: bool = False, anvil_version: int = 2) -> None:
        '''
        初始化一个时间轴解析器对象。<br>Initialize a `TimelineParser` object.
        
        :param dType: 随机元素类型。支持以下取值：<br>Random element type. The following values are supported:
        
            - augment: 强化符文。<br>Augment.
            - itemanvil: 装备锻造器。<br>Item anvil.
            - statanvil: 属性锻造器。<br>Stat anvil.
        :type dType: Literal["augment", "itemanvil", "statanvil"]
        :param locale: 时间轴文本语言。决定用于识别和校验的正则表达式中名称、位阶和标点符号的语言。支持以下选项：<br>Timeline text language, which determines the language of names, tiers and punctuation marks of regular expressions used for identification and verification. The following options are supported:
        
            - en_US: 英语（美国）。<br>English (US).
            - zh_CN: 中文（中国）。<br>Chinese (China).
        :type locale: Literal["en_US", "zh_CN"]
        :param useInternalName: 是否从时间轴文本中识别随机元素的内部使用代码。默认为假。<br>Whether to identify the internally used id of random elements from the timeline text. False by default.
        :type useInternalName: bool
        :param anvil_version: 锻造器版本。默认为第二版。<br>Anvil version. 2 by default.
        
            第一版锻造器的特征：<br>Features of anvil version 1:
            - 重随消耗选择界面重随次数。<br>One reroll consumes the number of rerolls of the selection screen.
            - 重随刷新所有选项。<br>One reroll resets all options.
            - 白银阶属性锻造器提供随机数值。<br>Silver stat anvils grant random values.
            
            第二版锻造器的特征：<br>Features of anvil version 2:
            - 重随消耗选项重随次数。<br>One reroll consumes the number of rerolls of each option.
            - 重随刷新一个选项。<br>One reroll resets one option.
            - 白银阶属性锻造器提供固定数值。<br>Silver stat anvils grant fixed values.
        :type anvil_version: int
        '''
        self.set_data_type(dType)
        self.set_locale(locale)
        self.set_useInternalName(useInternalName)
    
    #定义属性设置方法（Define attribute setting methods）
    def set_data_type(self, dType: str) -> None:
        '''
        设置时间轴文本的数据类型。<br>Set the data type of the timeline text.
        
        :param dType: 随机元素类型。支持以下取值：<br>Random element type. The following values are supported:
        
            - augment: 强化符文。<br>Augment.
            - itemanvil: 装备锻造器。<br>Item anvil.
            - statanvil: 属性锻造器。<br>Stat anvil.
        :type dType: Literal["augment", "itemanvil", "statanvil"]
        '''
        if dType.lower() in {"augment", "itemanvil", "statanvil"}:
            self.dType: str = dType.lower()
        else:
            raise TypeError('Invalid timeline data type! Expected one of "augment", "itemanvil" and "statanvil".')
    
    def init_regex(self) -> None:
        '''
        根据对象语言初始化正则表达式。<br>Initialize regular expressions according to the object language.
        '''
        if self.locale == "zh_CN":
            self.pSelection: re.Pattern[str] = self.pSelectionZH
            self.pOption: re.Pattern[str] = self.pOptionZH
            self.pMutation: re.Pattern[str] = self.pMutationZH
            self.separator: str = self.SEPARATOR_ZH
            self.hyphen: str = self.HYPHEN_ZH
            self.mutate_symbol: str = self.MUTATE_SYMBOL_ZH
        else:
            self.pSelection = self.pSelectionEN
            self.pOption = self.pOptionEN
            self.pMutation = self.pMutationEN
            self.separator = self.SEPARATOR_EN
            self.hyphen = self.HYPHEN_EN
            self.mutate_symbol = self.MUTATE_SYMBOL_EN
    
    def set_locale(self, locale: Locale) -> None:
        '''
        设置时间轴文本的语言。<br>Set the language of the timeline text.
        
        :param locale: 时间轴文本语言。决定用于识别和校验的正则表达式中名称、位阶和标点符号的语言。支持以下选项：<br>Timeline text language, which determines the language of names, tiers and punctuation marks of regular expressions used for identification and verification. The following options are supported:
        
            - en_US: 英语（美国）。<br>English (US).
            - zh_CN: 中文（中国）。<br>Chinese (China).
        :type locale: Literal["en_US", "zh_CN"]
        '''
        self.locale: Locale = locale
        self.init_regex()
    
    def set_useInternalName(self, useInternalName: bool) -> None:
        '''
        设置导入时间轴文本时，识别本地化名称还是内部代码。<br>Set whether to identify the localized name or internal id when importing timeline text.
        
        :param useInternalName: 是否从时间轴文本中识别随机元素的内部使用代码。默认为假。<br>Whether to identify the internally used id of random elements from the timeline text. False by default.
        :type useInternalName: bool
        '''
        self.useInternalName: bool = useInternalName
    
    #定义时间轴文本检验方法（Define timeline text verification methods）
    def isValidElementTier(self, tier: str, valid_tiers: set[str | int]) -> bool:
        '''
        判断用户输入的随机元素的位阶是否有效。<br>Judge whether the random element's tier from user input is valid.
        
        :param tier: 随机元素的位阶。<br>The tier of a random element.
        :type tier: str
        :param valid_tiers: 预定义的有效位阶集合。<br>A pre-defined set of random elements' tiers.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_tiers: set[str | int]
        :return: 随机元素的位阶的有效性。<br>Validity of the random element's tier.
        :rtype: bool
        '''
        return self.useInternalName and tier.isdigit() and int(tier) in valid_tiers or tier.lower() in valid_tiers
    
    def isValidElementName(self, name: str, valid_names: set[str]) -> bool:
        '''
        判断用户输入的随机元素的名称是否有效。<br>Judge whether the random element's name from user input is valid.
        
        :param name: 随机元素的名称。<br>The name of a random element.
        :type name: str
        :param valid_names: 预定义的有效随机元素名称集合。<br>A pre-defined set of random elements' names.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_names: set[str]
        :return: 随机元素的名称的有效性。<br>Validity of the random element's name.
        :rtype: bool
        '''
        if self.dType == "statanvil":
            return self.useInternalName and (name.lower() == "mrp" or name.lower() in valid_names) or not self.useInternalName and (name.lower() in valid_names or self.locale == "en_US" and name.lower() == "magic penetration shard" or self.locale == "zh_CN" and name == "法术穿透碎片") #固定法术穿透碎片和百分比法术穿透碎片的名字都是“法术穿透碎片”。必须要处理这一个特例（Both Fixed Magic Penetration Shard and Percentage Magic Penetration Shard use the name "Magic Penetration Shard". This special case must be discussed individually）
        else:
            return name.lower() in valid_names
    
    def isValidSelectionSource(self, source: str, valid_sources: set[str]) -> bool:
        '''
        判断用户输入的选择界面来源是否有效。<br>Judge whether the selection screen's source from user input is valid.
        
        :param source: 选择界面的来源。<br>The source of a selection screen.
        :type source: str
        :param valid_sources: 预定义的有效选择界面来源集合。<br>A pre-defined set of selection screens' sources.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_sources: set[str]
        :return: 选择界面的来源的有效性。<br>Validity of the selection screen's source.
        :rtype: bool
        '''
        return source.lower() in valid_sources
    
    def isValidOptionTiers(self, option: Option) -> bool:
        '''
        综合判断一个选项的变体是否都能获取其具体的位阶。<br>Comprehensively judge whether an option's variants can be determined specific tiers.
        
        一个选项的变体指的是其质变或突变后的选项。<br>The variant of an option refers to the option after transmutation or mutation.
        
        当且仅当一个选项满足以下条件时，该方法返回真：对于每个非叶结点，它的位阶不和它的任意一个子结点的位阶同时为空。（当然这里先假设选项有独特位阶。）<br>This method returns True when and only when an option satisfies the following condition: For every non-leaf node, its tier isn't simultaneously None with the tier of any of its child nodes. (Of course, here we assume that option has a unique tier.)
        
        :param option: 选项。<br>An option.
        :type option: Option
        :return: 选项的每个变体是否都能落实其具体的位阶。<br>Whether each variant of an option has a specific tier.
        :rtype: bool
        '''
        if "derivation" in option:
            return option.get("tier") is not None or all(map(lambda x: x.get("tier") is not None and self.isValidOptionTiers(x), option["derivation"]))
        else:
            return True
    
    def isValidSelectionTiers(self, selection: Selection) -> bool:
        '''
        综合判断一个选择界面的每个选项是否都能获取其具体的位阶。<br>Comprehensively judge whether each option in a selection screen can be determined a specific tier.
        
        当且仅当一个选择界面同时满足以下条件时，该方法返回真。<br>This method returns True when and only when a selection screen satisfies the following conditions.
        1. 选择界面位阶不和任意一个根选项的位阶同时为空。<br>The tier of the selection screen isn't simultaneously None with the tier of any root option.
        2. （已弃用）对于每个选项树的每个非叶结点，它的位阶不和它的任意一个子结点的位阶同时为空。<br>(Deprecated) For every non-leaf node of each option tree, its tier isn't simultaneously None with the tier of any of its child nodes.
        
        :param selection: 选择界面。<br>A selection screen.
        :type selection: Optional[str]
        :return: 选择界面的每个根选项是否都能落实其具体的位阶。<br>Whether each root option in a selection screen has a specific tier.
        :rtype: bool
        '''
        return selection.get("tier") is not None or not any(map(lambda x: x.get("tier") is None, selection["selections"]))
    
    #定义随机元素属性标准化方法（Define random element attribute normalization methods）
    def normalize_tier(self, rarity: str, tier_map: dict[str | int, str]) -> str:
        '''
        将时间轴文本中的位阶转化为程序内部使用的位阶。<br>Transform a tier in timeline text into the internally used tier.
        
        :param rarity: 时间轴文本中识别到的位阶。可以是英文单词，也可以是整数的字符串形式。<br>Tier identified from the timeline text. It can be either an English word or the string form of an integer.
        :type rarity: str
        :param tier_map: 位阶标准化字典。键是小写形式，值是标准大小写形式。<br>Tier normalization dictionary. Keys are all lower and values are in standard casing.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type tier_map: dict[str | int, str]
        :return: 程序内部使用的位阶。<br>Internally used tier.
        :rtype: str
        '''
        return tier_map[int(rarity) if self.useInternalName and rarity.isdigit() else rarity.lower()] #事先已经使用`isValidElementTier`方法检验过位阶（Tier has already been verified through `isValidElementTier` method）
    
    def get_tier_name(self, tier: str, tier_map: dict[str, str | int]) -> str:
        '''
        将程序内部使用的位阶转化为时间轴文本中的位阶。<br>Transform a selection screen tier into the tier of the timeline text.
        
        :param tier: 程序内部使用的位阶。<br>Internally used tier.
        :type tier: str
        :param tier_map: 位阶还原字典。键是位阶内部代码，值是本地化文本。<br>Tier restoration dictionary. Each key is an internal id and each value is a localized text.
        :type tier_map: dict[str, str | int]
        :return: 适用于时间轴文本的位阶。<br>Tier suitable for the timeline text.
        :rtype: str
        '''
        return str(tier_map[tier])
    
    def normalize_elementId(self, name: str, elementId_name_map: dict[str, str], tier: str = "") -> str:
        '''
        将时间轴文本的随机元素的名称转化为随机元素的代码。<br>Transform a random element's name in timeline text into a random element id.
        
        :param name: 随机元素的名称。可以是本地化名称或内部代码，不区分大小写。<br>a random element's name. It can be either a localized name or an internal id and is case-insensitive.
        :type name: str
        :param elementId_name_map: 从随机元素的名称到代码的映射字典。<br>A map from random elements' names to ids.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type elementId_name_map: dict[str, str]
        :param tier: 随机元素的位阶。必须是内部代码。<br>A random element's tier. Must be an internal id.

            该参数仅在数据类型为属性锻造器时生效。<br>This parameter takes effect only when the data type is stat anvil.
        :type tier: str
        :return: 随机元素的代码。<br>The random element's id.
        :rtype: str
        '''
        if self.dType == "statanvil" and (self.useInternalName and name.lower() == "mrp" or not self.useInternalName and name.lower() in {"法术穿透碎片", "magic penetration shard"}):
            if tier == "": #这里为了避免过多依赖其它类，所以没有声明非常严格的异常判断条件。但实际上它必须取`LoLRandomElementSequence.VALID_TIERS_STR`中的一个值，且大小写相匹配（To avoid depending on other classes too much, here I don't use a very strict condition. But actually, it must be a value of `LoLRandomElementSequence.VALID_TIERS_STR` with correct casing）
                raise ValueError('Invalid element tier. Expected one of "Silver", "Gold", "Prismatic" and "Sheenglow".')
            return "MRPP" if tier == "Prismatic" else "MRPF"
        else:
            return elementId_name_map[name.lower()]
    
    def get_element_name(self, elementId: str, elementName_id_map: dict[str, str]) -> str:
        '''
        将随机元素代码转化为时间轴文本中的随机元素的名称。<br>Transform a random element's id into the random element's name for timeline text.
        
        :param elementId: 随机元素的识别码。<br>The random element's id.
        :type elementId: str
        :param elementName_id_map: 从随机元素的代码到名称的映射字典。<br>A map from random elements' ids to names.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type elementName_id_map: dict[str, str]
        :return: 适用于时间轴文本的随机元素的本地化名称。<br>The random element's name for timeline text.
        :rtype: str
        '''
        if self.dType == "statanvil" and (elementId == "MRPP" or elementId == "MRPF"):
            if self.useInternalName:
                element_name: str = "MRP"
            else:
                element_name = "法术穿透碎片" if self.locale == "zh_CN" else "Magic Penetration Shard"
        else:
            element_name = elementName_id_map[elementId]
        return element_name
    
    #定义词法分析方法族（Define parsing method family）
    def parse_mutation(self, mutation_text: str, valid_tiers: set[str | int], tier_map: dict[str | int, str], valid_names: set[str], elementId_name_map: dict[str, str], line_index: int = 0, option_index_path: tuple[int, ...] = (0, )) -> tuple[int, Optional[list[Mutation]], dict[str, tuple[int, ...]]]:
        '''
        将突变文本加载成突变信息列表。<br>Load the mutation text as a list of `Mutation` objects.

        :param mutation_text: 突变文本。<br>Mutation text.
        
            突变文本以突变符号（“⇒”）开头。突变后的选项由突变时机、选项位阶、标签、等级（可选）和满级标记（可选）组成。<br>A mutation text starts with the mutation symbol ("=>"). A mutated option is composed of mutation time, option tier, label, value (optional), level (optional) and max-level symbol (optional).
            - 突变选项必须具有独特的选项位阶。<br>A mutated option must have a unique option tier.
        :type mutation_text: str
        :param valid_tiers: 预定义的有效位阶集合。用于检验选项文本中的位阶的合法性。<br>A pre-defined set of random elements' tiers. Used to verify the validity of the tier of the random element in the option text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_tiers: set[str | int]
        :param tier_map: 位阶标准化字典。除了规范大小写之外，还负责将数字字符串转化成相应的位阶。<br>Tier normalization dictionary. Apart from standardizing the cases, it also transform a number string into the corresponding tier.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type tier_map: dict[str | int, str]
        :param valid_names: 预定义的有效随机元素名称集合。用于检验选项文本中的随机元素的名称的合法性。<br>A pre-defined set of random elements' names. Used to verify the validity of the name of the random element in the option text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_names: set[str]
        :param elementId_name_map: 从随机元素的名称到代码的映射字典。<br>A map from random elements' names to ids.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type elementId_name_map: dict[str, str]
        :param line_index: 行索引。主要用于定位异常。默认为0，表示第一行。<br>Line index. Mainly used to locate the exception. The default value is 0, which means the first line.
        :type line_index: int
        :param option_index_path: 选项索引路径。主要用于定位异常。默认为`(0, )`，表示第一个根选项。<br>Option index. Mainly used to locate the exception. The default value is `(0, )`, which means the first root option.
        :type option_index_path: tuple[int, ...]
        :return: 一个三元组。<br>A three-tuple.
        
            第一个元素是状态码。<br>The first element is the status code.
            - 0: 成功加载得到突变数据。<br>Mutation data is successfully loaded.
            - 1: 正则表达式未识别到模式。<br>The regular expression fails to match any pattern.
            - 2: 突变选项数据存在逻辑错误。<br>A logical mistake exists in the mutated option data.
            
            第二个元素是一个突变选项列表。如果未从突变文本中识别到选项，则返回空对象。<br>The second element is a list of mutated `Option` objects. If no option is matched in the mutation text, then None is returned.
            
            第三个元素是异常结构体，存储异常类型及其出现位置。<br>The third element is the error structure, which stores the error types and their locations.
            
            状态码只对单次调用生效。如果需要汇总异常，请使用异常结构体。<br>Status code only applies to single call. To summarize the errors, please use the error structure.
        :rtype: tuple[int, Optional[list[Mutation]], dict[str, tuple[int, ...]]]
        '''
        mutatedOptionTexts: list[str] = mutation_text.split(self.mutate_symbol)[1:]
        mutations: list[Mutation] = []
        error_struct: dict[str, tuple[int, ...]] = {}
        error_location: tuple[int, ...] = (line_index, *option_index_path)
        for i, mutation_option_text in enumerate(mutatedOptionTexts):
            mutation_option_text: str = self.mutate_symbol + mutation_option_text
            if (matchObj := self.pMutation.search(mutation_option_text)):
                groups_option: dict[str, Any] = matchObj.groupdict()
                mutation: Mutation = {"option": {"id": ""}}
                #突变时机（Mutation time）
                mutateTime: Optional[str] = groups_option.get("time")
                mutateRound: Optional[str] = groups_option.get("round")
                if mutateTime is None and mutateRound is None:
                    error_struct["MISSING_MUTATION_TIME"] = (*error_location, i)
                    return (2, None, error_struct)
                else:
                    if mutateTime is not None:
                        mutation["time"] = mutateTime
                    if mutateRound is not None:
                        mutation["round"] = int(mutateRound)
                #突变选项（Mutated option）
                rarity: str = groups_option["tier"]
                name: str = groups_option["name"]
                level_str: Optional[str] = groups_option.get("level")
                level: int = 0 if level_str is None else int(level_str)
                isMaxLevel: bool = groups_option.get("maxlevel") is not None
                isValidTier: bool = self.isValidElementTier(rarity, valid_tiers)
                isValidName: bool = self.isValidElementName(name, valid_names)
                if isValidTier and isValidName:
                    mutatedOption: Option = {"id": ""}
                    #选项位阶（Option tier）
                    tier_norm: str = self.normalize_tier(rarity, tier_map)
                    mutatedOption["tier"] = tier_norm
                    #选项识别码（Option id）
                    elementId: str = self.normalize_elementId(name, elementId_name_map, tier_norm)
                    mutatedOption["id"] = elementId
                    #等级（Level）
                    if level != 0:
                        mutatedOption["level"] = level
                    #最大等级标记（Max level symbol）
                    if isMaxLevel:
                        mutatedOption["isMaxLevel"] = True
                    #形成结果（Form the result）
                    mutation["option"] = mutatedOption
                    mutations.append(mutation)
                else:
                    if not isValidTier:
                        error_struct["INVALID_TIER"] = (*error_location, i)
                    if not isValidName:
                        error_struct["INVALID_NAME"] = (*error_location, i)
                    return (2, None, error_struct)
            else:
                error_struct["MUTATION_NOT_MATCHED"] = (*error_location, i)
        return (0, mutations, error_struct)
    
    def parse_option(self, option_text: str, valid_tiers: set[str | int], tier_map: dict[str | int, str], valid_names: set[str], elementId_name_map: dict[str, str], parent_tier: Optional[str], line_index: int = 0, option_index_path: tuple[int, ...] = (0, )) -> tuple[int, Optional[Option], dict[str, tuple[int, ...]]]:
        '''
        将一个选项的时间轴文本加载成选项对象。<br>Load the timeline text of an option into an `Option` object.
        
        :param option_text: 选项文本。<br>Option text.
        
            一个独立的选项由以下部分组成：<br>A unique option is composed of the following parts:
            - （可选）选项位阶：当某个选项的位阶和整个选择界面的位阶不同，例如海克斯大乱斗的金色刷新和命令行乐队；或者一个选项质变后的子选项和该选项的位阶不同，如质变：棱彩阶由黄金阶质变为棱彩阶，则可以指定此选项位阶。<br>(Optional) Option tier: When the tier of an option is different from that of the whole selection screen, e.g. golden reroll and Command Line band in ARAM: Mayhem, or the tier of a transmuted sub-option is different from that of the original option, e.g. Transmute: Prismatic transforms the tier from Gold to Prismatic, then users can specify this option tier.
            - 标签：元素名称或代码。一个合法的标签应当存在于事先规定的可用标签集合中。<br>Label: An element's name or id. A valid label should be contained in a previously defined set of available labels.
            - （可选）等级：适用于26.09版本及以后的斗魂竞技场的强化符文。<br>(Optional) Level: Applies to augments in Arena after and including Patch 26.09.
            - （可选）满级标记：适用于26.09版本及以后的斗魂竞技场的强化符文。<br>(Optional) Max-level symbol: Applies to augments in Arena after and including Patch 26.09.
            - （可选）取值：适用于26.09版本之前的斗魂竞技场的属性锻造器、碎片增幅碎片和关爱包裹。<br>(Optional) Value: Applies to stat anvils before Patch 26.09, Shardholder Value Shard and Care Package.
            - （可选）重随标记：适用于26.09版本及以后的斗魂竞技场和海克斯大乱斗的强化符文。<br>(Optional) Reroll symbol: Applies to augments in Arena and ARAM: Mayhem after and including Patch 26.09.
            - （可选）已选择标记。用“（√）”表示。<br>(Optional) Picked symbol, represented by "(√)".
            
            示例（Example）：
            - “力量碎片”<br>"Mighty Shard"
            - “两个随机碎片（200）（√）”<br>"Two Random Shards (200) (√)"
            - “棱彩阶—秘术冲拳”<br>"Prismatic - Mystic Punch"
            - “魔法转物理 2级（最大）”<br>"EscAPADe Lv. 2 (Max)"
        :type option_text: str
        :param valid_tiers: 预定义的有效位阶集合。用于检验选项文本中的位阶的合法性。<br>A pre-defined set of random elements' tiers. Used to verify the validity of the tier of the random element in the option text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_tiers: set[str | int]
        :param tier_map: 位阶标准化字典。除了规范大小写之外，还负责将数字字符串转化成相应的位阶。<br>Tier normalization dictionary. Apart from standardizing the cases, it also transform a number string into the corresponding tier.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type tier_map: dict[str | int, str]
        :param valid_names: 预定义的有效随机元素名称集合。用于检验选项文本中的随机元素的名称的合法性。<br>A pre-defined set of random elements' names. Used to verify the validity of the name of the random element in the option text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_names: set[str]
        :param elementId_name_map: 从随机元素的名称到代码的映射字典。<br>A map from random elements' names to ids.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type elementId_name_map: dict[str, str]
        :param parent_tier: 父选项的位阶。必须是内部代码。用于继承位阶，以及区分名称相同的随机元素。<br>The parent option's tier. Must be an internal id. Used to inherit tier and distinguish random elements with the same name.
        
            对于根选项，父选项的位阶指的是选择界面位阶。<br>For a root option, this parameter refers to the selection screen's tier.
            
            该参数的签名表明它可以是None，但实际上，只有选择界面位阶可以是None，因为荣誉嘉宾萨科允许选择界面可以没有固定的位阶。这也就意味着，只有在尝试加载一个独立根选项时，这个参数才可以指定为None。在加载根选项的任意层级的子选项时，都不应该也不可能（由于加载选项树方法中位阶栈的设计）将此参数设置为None。换句话说，签名的可选标志很大程度上是起到应对严格的类型检查模式的作用。<br>The signature of this parameter shows it can be None, but actually only the selection screen tier can be None, because GoH Shaco allows it. This means only when the program is parsing an individual root option can this parameter be specified as None. When the program is parsing a child option at any level under the root option, this parameter shouldn't and can't (thanks to the design of `tier_stack` in `parse_option_tree` method) be specified as None. In other words, the `Optional` label of the signature deals with the strict type checking mode to a large degree.
        :type parent_tier: Optional[str]
        :param line_index: 行索引。主要用于定位异常。默认为0，表示第一行。<br>Line index. Mainly used to locate the exception. The default value is 0, which means the first line.
        :type line_index: int
        :param option_index_path: 选项索引路径。主要用于定位异常。默认为`(0, )`，表示第一个根选项。<br>Option index. Mainly used to locate the exception. The default value is `(0, )`, which means the first root option.
        :type option_index_path: tuple[int, ...]
        :return: 一个三元组。<br>A three-tuple.
        
            第一个元素是状态码。<br>The first element is the status code.
            - 0: 成功加载得到选项数据。<br>Option data is successfully loaded.
            - 1: 正则表达式未识别到模式。<br>The regular expression fails to match any pattern.
            - 2: 选项数据存在逻辑错误。<br>A logical mistake exists in the option data.
            
            第二个元素是一个不含派生字段的选项对象。如果未从选项文本中识别到选项，则返回空对象。<br>The second element is an `Option` object that doesn't contain "derivation" field. If no option is matched in the option text, then None is returned.
            
            第三个元素是异常结构体，存储异常类型及其出现位置。<br>The third element is the error structure, which stores the error types and their locations.
            
            状态码只对单次调用生效。如果需要汇总异常，请使用异常结构体。<br>Status code only applies to single call. To summarize the errors, please use the error structure.
        :rtype: tuple[int, Optional[Option], dict[str, tuple[int, ...]]]
        '''
        error_struct: dict[str, tuple[int, ...]] = {}
        error_location: tuple[int, ...] = (line_index, *option_index_path)
        if (matchObj := self.pOption.search(option_text.lower())):
            groups_option: dict[str, Any] = matchObj.groupdict()
            rarity: Optional[str] = groups_option["tier"] #选项的独特位阶。如果是None，则沿用选择界面的位阶（The unique tier of the option. If it's None, then the tier of the selection screen will be used）
            name: str = groups_option["name"] #选项的本地化名称（The option's localized name）
            expr: Optional[str] = groups_option.get("value")
            if expr is None:
                value: float = 0 #选项取值（Option value）
            else:
                try:
                    value = round(aEval(expr), self.DECIMAL_PLACE_COUNT) #避免输出一些较长的浮点数（Avoid outputting some float that appears to be long）
                except:
                    error_struct["INVALID_VALUE_EXPRESSION"] = error_location
                    return (2, None, error_struct)
            level_str: Optional[str] = groups_option.get("level")
            level: int = 0 if level_str is None else int(level_str)
            isMaxLevel: bool = groups_option.get("maxlevel") is not None
            rerolled: bool = groups_option.get("rerolled") is not None #选项是否被重随。适用于斗魂竞技场V4及以后和海克斯大乱斗（Whether the option is rerolled. Applies to Arena after and including V4 and ARAM: Mayhem）
            picked: bool = groups_option.get("picked") is not None #选项是否被选择（Whether the option is picked）
            mutation: Optional[str] = groups_option.get("mutation")
            isValidTier: bool = rarity is None or self.isValidElementTier(rarity, valid_tiers)
            isValidName: bool = self.isValidElementName(name, valid_names)
            if isValidTier and isValidName:
                option: Option = {"id": ""}
                #选项位阶（Option tier）
                if rarity is None:
                    if parent_tier is None: #只有根选项才可能执行此分支（This branch may be executed only when `option_text` represents a root option）
                        error_struct["NOTGIVEN_OPTION_TIER"] = error_location
                        return (2, None, error_struct)
                    else:
                        tier_norm = parent_tier
                else:
                    tier_norm: str = self.normalize_tier(rarity, tier_map)
                    option["tier"] = tier_norm
                #选项识别码（Option id）
                elementId: str = self.normalize_elementId(name, elementId_name_map, tier_norm)
                option["id"] = elementId
                #取值（Value）
                if value != 0:
                    option["value"] = value
                #等级（Level）
                if level != 0:
                    option["level"] = level
                #最大等级标记（Max level symbol）
                if isMaxLevel:
                    option["isMaxLevel"] = True
                #重随状态（Rerolled status）
                if rerolled:
                    option["rerolled"] = True
                #已选择状态（Picked status）
                if picked:
                    option["picked"] = True
                #突变文本（Mutation text）
                if mutation is not None:
                    status, mutations, error = self.parse_mutation(mutation, valid_tiers, tier_map, valid_names, elementId_name_map, line_index = line_index, option_index_path = option_index_path)
                    if mutations is None:
                        return (status, None, error)
                    elif len(mutations) > 0:
                        option["mutation"] = mutations
                #返回结果（Return the result）
                return (0, option, error_struct)
            else:
                if not isValidTier:
                    error_struct["INVALID_TIER"] = error_location
                if not isValidName:
                    error_struct["INVALID_NAME"] = error_location
                return (2, None, error_struct)
        else:
            error_struct["OPTION_NOT_MATCHED"] = error_location
            return (1, None, error_struct)
    
    def parse_option_tree(self, option_text: str, valid_tiers: set[str | int], tier_map: dict[str | int, str], valid_names: set[str], elementId_name_map: dict[str, str], tier: Optional[str], line_index: int = 0, option_index: int = 0) -> tuple[int, Optional[Option], dict[str, tuple[int, ...]]]:
        '''
        将一个涉及重随或质变的选项文本加载成选项对象。<br>Load the timeline text of an option that may involve reroll or transmutation into an `Option` object.
        
        该方法通过栈来构建选项树，对选项文本依次遍历每一个字符，在遍历到重随符号、转变符号和左右圆括号时，执行特定操作。<br>This method uses a stack to build the tree. It traverses each character in the option text. Once it traverses a reroll symbol, a transmute symbol or a left or right parenthesis, it'll perform specific operations.
        
        :param option_text: 可能涉及重随或质变的选项文本。<br>Option text that may involve reroll or transmutation or not.
        
            下面列举选项文本中可能涉及的符号及其含义。<br>Symbols that may be involved in the option text are listed below, together with their meanings.
            - "↻": 重随（Reroll）
            - "→" | "->": 质变（Transmutation）
            - "⇒" | "=>": 突变（Mutation）
            - "（" | "(": 下一层的开始（Beginning of the next level）
            - "）" | ")": 当前层的结束（End of the current level）
            
            这里要求选项文本的每一级必须正好被一对圆括号包围。未来也许可以在本类中添加一个方法，专门对时间轴文本进行处理，从而在没有二义性的情况下将一些被省略的圆括号补充回来，以便本方法进行分析。<br>Here each level in the timeline text must be enclosed by a pair of parentheses. A class may be added to this class in the future, which specifically handles the timeline text to restore any omitted parentheses (where this can be done unambiguously) so that this method can parse it.
        :type option_text: str
        :param valid_tiers: 预定义的有效位阶集合。用于检验选项文本中的位阶的合法性。<br>A pre-defined set of random elements' tiers. Used to verify the validity of the tier of the random element in the option text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_tiers: set[str | int]
        :param tier_map: 位阶标准化字典。除了规范大小写之外，还负责将数字字符串转化成相应的位阶。<br>Tier normalization dictionary. Apart from standardizing the cases, it also transform a number string into the corresponding tier.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type tier_map: dict[str | int, str]
        :param valid_names: 预定义的有效随机元素名称集合。用于检验选项文本中的随机元素的名称的合法性。<br>A pre-defined set of random elements' names. Used to verify the validity of the name of the random element in the option text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_names: set[str]
        :param elementId_name_map: 从随机元素的名称到代码的映射字典。<br>A map from random elements' names to ids.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type elementId_name_map: dict[str, str]
        :param tier: 随机元素选择界面的位阶。必须是内部代码。用于继承位阶，区分名称相同的随机元素。<br>A random element's selection screen's tier. Must be an internal id. Used to inherit tier and distinguish random elements with the same name.
        :type tier: Optional[str]
        :param line_index: 行索引。主要用于定位异常。默认为0，表示第一行。<br>Line index. Mainly used to locate the exception. The default value is 0, which means the first line.
        :type line_index: int
        :param option_index: 选项树索引。主要用于定位异常。默认为0，表示第一个选项树。<br>Option index. Mainly used to locate the exception. The default value is `(0, )`, which means the first option tree.
        :type option_index: int
        :return: 一个三元组。<br>A three-tuple.
        
            第一个元素是状态码。<br>The first element is the status code.
            - -1: 预期之外的异常。<br>Unexpected exception.
            - 0: 成功加载得到选项树。<br>Option tree is successfully loaded.
            - 1: 正则表达式未识别到某个特定的选项。<br>The regular expression fails to match some option.
            - 2: 选项数据存在逻辑错误。<br>A logical mistake exists in the option data.
            - 3: 选项树存在逻辑错误。<br>A logical mistake exists in the option tree.
            
            第二个元素是一个可能含有派生字段的选项对象。如果选项识别和建树的过程出现任何异常，则返回空对象。<br>The second element is an `Option` object that may or may not contain "derivation" field. If any exception occurs to option identification and tree building, then None is returned.
            
            第三个元素是异常结构体，存储异常类型及其出现位置。<br>The third element is the error structure, which stores the error types and their locations.
            
            状态码只对单次调用生效。如果需要汇总异常，请使用异常结构体。<br>Status code only applies to single call. To summarize the errors, please use the error structure.
        :rtype: tuple[int, Optional[Option], dict[str, tuple[int, ...]]]
        '''
        #参数预处理（Parameter preprocessing）
        option_text = option_text.lower().strip().replace("->", "→") #将占用两个字符的英文质变符号替换为一个字符，以简化后续讨论（Replace the transmutation symbol that takes up two characters with one character to simplify subsequent discussion）
        #定义一些正则表达式，用于区分作为正文的一部分的括号和作为关系符号的括号（Define some regular expressions to distinguish parentheses as a part of the content from those as relation symbols）
        pNumberZH: re.Pattern[str] = re.compile(rf"（\s*{self._sExpression}\s*）")
        pNumberEN: re.Pattern[str] = re.compile(rf"\(\s*{self._sExpression}\s*\)")
        pNumber: re.Pattern[str] = pNumberZH if self.locale == "zh_CN" else pNumberEN
        pPickedSymbolZH: re.Pattern[str] = re.compile(self.PICKED_SYMBOL_ZH)
        pPickedSymbolEN: re.Pattern[str] = re.compile(self.PICKED_SYMBOL_EN)
        pPickedSymbol: re.Pattern[str] = pPickedSymbolZH if self.locale == "zh_CN" else pPickedSymbolEN
        pRerollSymbolZH: re.Pattern[str] = re.compile(self.REROLL_SYMBOL_ZH)
        pRerollSymbolEN: re.Pattern[str] = re.compile(self.REROLL_SYMBOL_EN)
        pRerollSymbol: re.Pattern[str] = pRerollSymbolZH if self.locale == "zh_CN" else pRerollSymbolEN
        pMaxLevelSymbolZH: re.Pattern[str] = re.compile(self.MAXLEVEL_SYMBOL_ZH)
        pMaxLevelSymbolEN: re.Pattern[str] = re.compile(self.MAXLEVEL_SYMBOL_EN)
        pMaxLevelSymbol: re.Pattern[str] = pMaxLevelSymbolZH if self.locale == "zh_CN" else pMaxLevelSymbolEN
        pMutateTimeZH: re.Pattern[str] = re.compile(self.MUTATE_TIME_ZH)
        pMutateTimeEN: re.Pattern[str] = re.compile(self.MUTATE_TIME_EN)
        pMutateTime: re.Pattern[str] = pMutateTimeZH if self.locale == "zh_CN" else pMutateTimeEN
        content_bracket_patterns: list[re.Pattern[str]] = [pNumber, pPickedSymbol, pRerollSymbol, pMaxLevelSymbol, pMutateTime] #被这些正则表达式识别到的括号一律属于选项的正文部分（Any parenthesis identified by any of these regular expressions is treated as a part of the option's content）
        #定义一些函数，判断括号是不是作为选项的正文的一部分（Define some function to judge whether a parenthesis is a part of the option's content）
        def isContent_leftBracket(index: int) -> bool:
            '''
            判断左圆括号是不是选项的正文的一部分，而不是关系符号。<br>Judge whether a left parenthesis is a part of the option's content instead of a relation symbol.
            
            :param index: 左圆括号的位置。<br>The location of the left parenthesis.
            :type index: int
            :return: 指定位置的左圆括号是不是选项的正文的一部分。<br>Whether the left parenthesis is a part of the option's content.
            :rtype: bool
            '''
            return (option_text[index] == "（" or option_text[index] == "(") and any(map(lambda x: (matchObj := x.search(option_text[index:])) and matchObj.start() == 0, content_bracket_patterns))
        
        def isContent_rightBracket(index: int) -> bool:
            '''
            判断右圆括号是不是选项的正文的一部分，而不是关系符号。<br>Judge whether a right parenthesis is a part of the option's content instead of a relation symbol.
            
            :param index: 右圆括号的位置。<br>The location of the right parenthesis.
            :type index: int
            :return: 指定位置的右圆括号是不是选项的正文的一部分。<br>Whether the right parenthesis is a part of the option's content.
            :rtype: bool
            '''
            return (option_text[index] == "）" or option_text[index] == ")") and any(map(lambda x: (matchObjs := list(x.finditer(option_text[:i + 1]))) and len(matchObjs) > 0 and matchObjs[-1].end() == index + 1, content_bracket_patterns))
        #栈初始化（Stack initialization）
        index_stack: list[int] = [] #存储当前正在处理的选项的各级索引。初始状态为第一个根选项。用于定位异常（Store each level's index of the currently handled option. The initial status is the first root option. Used to locate the exception）
        option_stack: list[Option] = [] #临时存储遍历到的选项。最后两个元素作为父结点和子结点的指针（Temporarily store traversed options. The final two elements are pointers to the parent node and the child node）
        tier_stack: list[Optional[str]] = [tier] #临时存储遍历到的位阶。用于确定子结点的位阶（Temporarily stores traversed tiers. Used to determine the child node's tier）
        option_text_tmp: str = "" #临时存储独立选项文本（Temporarily stores the individual option text）
        error_struct: dict[str, tuple[int, ...]] = {}
        error_location: tuple[int, ...] = (line_index, option_index)
        for i, char in enumerate(option_text): #例如：“质变：混沌（√）→（终极刷新+回归基本功）”【For example: "Transmute: Chaos (√) -> (Ultimate Revolution + Back to Basics)"】
            if isContent_leftBracket(i) or isContent_rightBracket(i): #作为正文部分的括号应当直接添加为独立选项文本的一部分（Parenthesis as a part of the content should be appended into the end of the individual option text）
                option_text_tmp += char
            elif char in {"→", "+", "）", ")"}: #标志一个独立选项的结束（Marks the end of an individual option）
                #构建选项（Construct the option）
                if option_text_tmp.strip() != "": #在遇到两个连续的结束关系符号时，独立选项文本会变成空字符串或一堆空格。此时不应对现存选项执行任何操作（When the program encounters two consecutive ending relation symbols, the individual option text will become an empty string or spaces. In that case, no operation should be performed to any present option）
                    #根据独立选项文本构建选项（Construct the option based on the individual option text）
                    status, option, error = self.parse_option(option_text_tmp.strip(), valid_tiers, tier_map, valid_names, elementId_name_map, tier_stack[-1], line_index = line_index, option_index_path = (option_index, *index_stack))
                    if option is None:
                        return (status, None, error)
                    if char == "→":
                        option["derivation"] = [] #遇到箭头意味着出现子选项，则需要引入派生字段（When the program encounters an arrow, it means there will be child options. It's time to introduce "derivation" field）
                    #追加选项（Append option）
                    option_stack.append(option)
                    tier_stack.append(option.get("tier") or tier_stack[-1]) #这表明，只要在某个时刻，位阶栈的最后一个元素不是None，那么从今往后位阶栈的最后一个元素都不可能是None（This indicates that as soon as the last element of the tier stack isn't None at some point, then from that point forward, the last element of the tier stack can never be None）
                #设置指针（Set the pointer）
                if char in {"+", "）", ")"}:
                    #设置父子关系（Set the parent-child relationship）
                    parent_option: Option = option_stack[-2] #不需要担心下标越界问题，因为在遇到这些字符的时候，选项栈中一定存在至少两个元素。这一行代码解释了选项栈的存在的必要性（No worries about IndexError. When the program encounters any of these characters, there must be at least two elements in the option stack. This line of code explains the necessity of existence of the option stack）
                    child_option: Option = option_stack[-1]
                    if not "derivation" in parent_option: #异常处理，同时适配严格的类型检查模式。如果前面程序书写正确的话，程序不会执行此分支（Exception handling, meanwhile adapt to the strict type checking mode. If the program was written correctly previously, this branch shouldn't be executed）
                        parent_option["derivation"] = []
                    parent_option["derivation"].append(child_option)
                    #回退指针（Roll back the pointer）
                    if char == "+": #兄弟结点（Sibling）
                        index_stack[-1] += 1 #递增当前索引（Increment the current index）
                    else:
                        index_stack.pop(-1) #遇到右括号则返回父结点（When the program encounters a right parenthesis, return to the parent node）
                    option_stack.pop(-1) #即将处理同一层级的后一个结点或父节点。先将当前层级的最后一个结点清除（The next node of the same level or the parent node will be handled. Remove the last node of the current level）
                    tier_stack.pop(-1)
                #重置选项文本（Reset option text）
                option_text_tmp = ""
            elif char == "（" or char == "(": #新一层的开始（Start of a new layer）
                index_stack.append(0) #接下来加载的是新一层的第一个选项（Next, parse the first option of a new level）
                # option_text_tmp = "" #因为左括号是紧跟在质变或突变符号后的，所以没有必要执行这一步（Because the left parenthesis is next to the transmutation or mutation symbol, there's no need to perform this step）
            else:
                option_text_tmp += char
        else: #没有任何质变时执行此部分（This branch is executed when there's not any derivation）
            if option_text_tmp.strip() != "":
                status, option, error = self.parse_option(option_text_tmp.strip(), valid_tiers, tier_map, valid_names, elementId_name_map, tier_stack[-1], line_index = line_index, option_index_path = (option_index, *index_stack))
                if option is None:
                    return (status, None, error)
                option_stack.append(option)
                tier_stack.append(option.get("tier") or tier_stack[-1])
        if len(option_stack) == 1: #在选项文本合法的情况下，最后选项栈中一定有且仅有一个选项结点。它就是根结点（If the option text is legal, the option stack will contain exactly one option node - the root node）
            test_option: Option = option_stack[0].copy() #虽然有些值并没有被深度复制，但是这里只是修改位阶字段，所以不会影响到原始选项（Although some values aren't deeply copied, here only the tier field is changed, so it won't influence the original option）
            if tier is not None: #这个条件从程序设计的逻辑上讲应该是恒成立的（This condition should always hold in terms of the programming logic）
                test_option["tier"] = tier
            if self.isValidOptionTiers(test_option):
                return (0, option_stack[0], error_struct)
            else:
                error_struct["INVALID_TIER_TREE"] = error_location
                return (3, None, error_struct)
        else:
            error_struct["PROGRAM_DESIGN_FLAW"] = error_location
            return (-1, None, error_struct)
    
    def parse_selection(self, selection_text: str, valid_sources: set[str], source_map: dict[str, str], valid_tiers: set[str | int], tier_map: dict[str | int, str], valid_names: set[str], elementId_name_map: dict[str, str], line_index: int = 0) -> tuple[int, Optional[list[Selection]], dict[str, tuple[int, ...]]]:
        '''
        将一个选择行为的时间轴文本加载成选择对象。<br>Load the timeline text of a selection behavior into `Selection` objects.
        
        :param selection_text: 选择行为文本。<br>Selection behavior text.
        
            一个选择行为由以下部分组成：<br>A selection behavior is composed of the following parts:
            - （已弃用）序号：表示该选择行为是时间轴的第几个。因为选择行为是一个个验证并存储到随机元素时间序列中的，而时间序列的数据结构是列表，实际使用的是列表的下标，即从0开始，所以序号信息会被丢失。<br>(Deprecated) Index: Indicates the position of a given selection behavior in the timeline. Because selection behaviors are verified and stored one by one into the random element sequence, which is implemented as a list, the actual storage relies on list indices starting from 0. Consequently, this index information will be lost.
            - （可选）来源：触发此选择界面的装备或事件的名称或代码。随等级或回合自动发放的强化符文没有来源。<br>(Optional) Source: The name or id of an item or an event that triggers this selection screen. An augment automatically provided based on champion level or round number doesn't have a source.
            - （可选）位阶：整个选择界面的位阶。当选择界面没有固定的位阶时，如荣誉嘉宾萨科，且每个根选项都有位阶时，则不应指定此项。<br>(Optional) Tier: The tier of the whole selection screen. When a selection screen doesn't have a fixed tier, like under the influence of GoH Shaco, and each root option has a tier, then the user shouldn't specify it.
            - 选项：用顿号分隔。通过解析选项树方法进行处理。<br>Options: Delimited by commas. Handled by `parse_option_tree` method.
        :type selection_text: str
        :param valid_sources: 预定义的有效来源集合。用于检验时间轴文本中的来源的合法性。<br>A pre-defined set of selection screens' sources. Used to verify the validity of the source of the selection screen in the timeline text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_sources: set[str]
        :param source_map: 来源标准化字典。<br>Source normalization dictionary.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :param valid_tiers: 预定义的有效位阶集合。用于检验时间轴文本中的位阶的合法性。<br>A pre-defined set of random elements' tiers. Used to verify the validity of the tier of the random element in the timeline text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_tiers: set[str]
        :param tier_map: 位阶标准化字典。除了规范大小写之外，还负责将数字字符串转化成相应的位阶。<br>Tier normalization dictionary. Apart from standardizing the cases, it also transform a number string into the corresponding tier.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type tier_map: dict[str | int, str]
        :param valid_names: 预定义的有效随机元素名称集合。用于检验时间轴文本中的随机元素的名称的合法性。<br>A pre-defined set of random elements' names. Used to verify the validity of the name of the random element in the timeline text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type valid_names: set[str]
        :param elementId_name_map: 从随机元素的名称到代码的映射字典。<br>A map from random elements' names to ids.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type elementId_name_map: dict[str, str]
        :param line_index: 行索引。主要用于定位异常。默认为0，表示第一行。<br>Line index. Mainly used to locate the exception. The default value is 0, which means the first line.
        :type line_index: int
        :return: 一个三元组。<br>A three-tuple.
        
            第一个元素是状态码。状态码的个位见选项词法分析方法。状态码的十位含义如下：<br>The first element is the status code. Refer to `parse_option` method for the meaning of the ones place of the status code. The meanings of the tens place of the status code are as follows:
            - -1: 预期之外的异常。<br>Unexpected exception.
            - 0: 成功加载得到选择行为。<br>Selection behavior is successfully loaded.
            - 1: 正则表达式未识别到某个特定的选项。<br>The regular expression fails to match some option.
            - 2: 选项数据存在逻辑错误。<br>A logical mistake exists in the option data.
            - 3: 选项树存在逻辑错误。<br>A logical mistake exists in the option tree.
            - 4: 正则表达式未识别到选择界面。<br>The regular expression fails to match any selection screen.
            - 5: 选择行为存在逻辑错误。<br>A logical mistake exists in the selection behavior.
            
            第二个元素是一个选择行为列表。如果未识别到选择界面或者选项识别和建树的过程中出现任何异常，则返回空对象。<br>The second element is a seletion behavior list. If no selection behavior is matched, or any exception occurs to option identification and tree building, then None is returned.
            
            第三个元素是异常结构体，存储异常类型及其出现位置。<br>The third element is the error structure, which stores the error types and their locations.
            
            状态码只对单次调用生效。如果需要汇总异常，请使用异常结构体。<br>Status code only applies to single call. To summarize the errors, please use the error structure.
        :rtype: tuple[int, Optional[list[Selection]], dict[str, int | tuple[int, ...]]]
        '''
        error_struct: dict[str, tuple[int, ...]] = {}
        error_location: tuple[int, ...] = (line_index, )
        if matchObj := self.pSelection.search(selection_text.lower()):
            groups: dict[str, Any] = matchObj.groupdict()
            source: Optional[str] = groups["source"] #选择界面来源（Source of the selection screen）
            rarity: Optional[str] = groups["tier"]
            screen_rerolled: bool = groups.get("rerolled") is not None #选择界面是否被重随过。适用于前三代斗魂竞技场（Whether the selection screen has been rerolled. Applies to the first three runs of Arena）
            options_text: Optional[str] = groups["options"]
            if source is not None and options_text is not None:
                isValidTier: bool = rarity is None or self.isValidElementTier(rarity, valid_tiers)
                isValidSource: bool = self.isValidSelectionSource(source, valid_sources)
                if isValidTier and isValidSource:
                    #位阶（Tier）
                    tier_norm: Optional[str] = None if rarity is None else self.normalize_tier(rarity, tier_map) #选择界面位阶（Selection screen tier）
                    #来源（Source）
                    sourceKey: str = source_map[source.lower()]
                    #选项部分（Option part）
                    option_rerolled_count: int = 0 #记录重随的选项数量以便校验（Record the number of rerolled options for verification）
                    picked_count: int = 0 #记录选择的选项数量以便校验（Record the number of selected options for verification）
                    options_supply: list[Option] = []
                    options_reroll: list[Option] = []
                    options_select: list[Option] = []
                    for i, option_text in enumerate(options_text.split(self.separator)):
                        status, option_select, error = self.parse_option_tree(option_text, valid_tiers, tier_map, valid_names, elementId_name_map, tier_norm, line_index = line_index, option_index = i)
                        if option_select is None:
                            return (status, None, error)
                        option_rerolled_count += option_select.get("rerolled", False)
                        picked_count += option_select.get("picked", False)
                        option_supply: Option = copy.deepcopy(option_select)
                        for key in ["rerolled", "picked", "derivation", "mutation"]:
                            if key in option_supply:
                                del option_supply[key] #从供应选项中移除不该出现的键（Remove keys that shouldn't exist from a supplied option）
                        option_reroll: Option = copy.deepcopy(option_select)
                        for key in ["picked", "derivation", "mutation"]:
                            if key in option_reroll:
                                del option_reroll[key] #从重随选项中移除不该出现的键（Remove keys that shouldn't exist from a rerolled option）
                        if "rerolled" in option_select:
                            del option_select["rerolled"] #从已选择的选项中移除重随键（Remove reroll key from a selected option）
                        options_supply.append(option_supply)
                        options_reroll.append(option_reroll)
                        options_select.append(option_select)
                    #确定整体重随状态（Determine the rerolled status）
                    rerolled: bool = screen_rerolled or option_rerolled_count > 0 #虽然下文规定`option_rerolled_count > 1`不合法，但是它是有含义的，代表选择界面中有多个选项被重随，只不过用户忘记拆成多个重随行为了（Although `option_rerolled_count > 1` is declared illegal in the following context, here it means multiple options are rerolled in a selection screen. It's just that the user forgot to split it into multiple reroll behaviors）
                    #赋值（Assignment）
                    selection_supply: Selection = {
                        "action": "supply",
                        "selections": options_supply,
                        "source": sourceKey
                    }
                    selection_reroll: Selection = {
                        "action": "reroll",
                        "selections": options_reroll,
                        "source": sourceKey
                    }
                    selection_select: Selection = {
                        "action": "select",
                        "selections": options_select,
                        "source": sourceKey
                    }
                    if screen_rerolled:
                        selection_reroll["rerolled"] = True
                    if tier_norm is not None:
                        selection_supply["tier"] = tier_norm
                        selection_reroll["tier"] = tier_norm
                        selection_select["tier"] = tier_norm
                    if self.isValidSelectionTiers(selection_select):
                        if picked_count <= 1 and option_rerolled_count <= 1:
                            if picked_count == 0: #本程序规定：①只有已选择标记的时间轴文本可以同时产生一个供应动作和一个选择动作；②既有重随标记又有已选择标记的时间轴文本可以同时产生一个重随动作和一个选择动作；③只有重随标记的时间轴文本不允许同时产生一个供应动作和一个重随动作，因为不知道重随的选项在重随前是什么。（这三条规定是很合理的，因为供应和重随标志着一个选择界面的出现，而选择标志着一个选择界面的结束。）所以，这里讨论`picked_count == 0`的代码比讨论`option_rerolled_count == 0`的代码要好写，只需要对待返回的选择行为列表的第一个元素进行讨论即可【This program specifies: ① A timeline text with only a picked symbol can produce a supply action and a selection action. ② A timeline text with both a reroll symbol and a picked symbol can produce a reroll action and a select action. ③ A timeline text with only a reroll symbol isn't allowed to produce both a supply action and a reroll action, because we don't know what the rerolled option is before the reroll. (The three rules are reasonable, because supply and reroll mark the appearance of a selection screen, while selection marks the end of a selection screen.) Therefore, it's easier to write code based on the condition `picked_count == 0` than it is to write code based on `option_rerolled_count == 0`, as one only needs to examine the first element of the selection behavior list to return】
                                return (0, [selection_reroll if rerolled else selection_supply], error_struct)
                            else:
                                return (0, [selection_reroll if rerolled else selection_supply, selection_select], error_struct)
                        else:
                            if option_rerolled_count > 1:
                                error_struct["AMBIGUOUS_REROLL_ORDER"] = error_location
                            if picked_count > 1:
                                error_struct["INCORRECT_PICK_COUNT"] = error_location
                            return (5, None, error_struct)
                    else:
                        error_struct["NOTGIVEN_SELECTION_TIER"] = error_location
                        return (5, None, error_struct)
                else:
                    if not isValidTier:
                        error_struct["INVALID_SELECTION_TIER"] = error_location
                    if not isValidSource:
                        error_struct["INVALID_SELECTION_SOURCE"] = error_location
                    return (5, None, error_struct)
            else:
                if source is None:
                    error_struct["SOURCE_NOT_MATCHED"] = error_location
                if options_text is None:
                    error_struct["OPTION_TEXT_NOT_MATCHED"] = error_location
                return (4, None, error_struct)
        else:
            error_struct["SELECTION_NOT_MATCHED"] = error_location
            return (4, None, error_struct)
    
    #定义导出方法族（Define export method family）
    def export_mutation(self, mutation: Mutation, tier_map: dict[str, str | int], elementName_id_map: dict[str, str]) -> str:
        '''
        将一段突变信息导出为时间轴文本。<br>Export a piece of mutation data as timeline text.
        
        这个方法与`parse_mutation`方法互为逆运算。<br>This method is the inverse operation of `parse_option` method.
        
        :param mutation: 突变信息。<br>A `Mutation` object.
        
            一个突变对象包括时间或回合字段，还有选项字段。选项字段的值是一个只有位阶、识别码、等级、最大等级标志和取值等字段的选项对象。<br>A `Mutation` object contains "time" or "round" field and an "option" field. The value of the "option" field is an `Option` object with only "tier", "id", "level", "isMaxLevel" and "value" fields.
        :type mutation: Mutation
        :param tier_map: 位阶还原字典。<br>Tier restoration dictionary.
        
            在指定`useInternalName`属性为真时，如果用户需要返回位阶字符串，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, if the user needs to return the tier string, the user can provide a dictionary with identical keys and values.
        :type tier_map: dict[str, str | int]
        :param elementName_id_map: 从随机元素的代码到名称的映射字典。<br>A map from random elements' ids to names.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
            
            在指定`useInternalName`属性为真时，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, the user can provide a dictionary with identical keys and values.
        :type elementName_id_map: dict[str, str]
        :return: 一次突变的时间轴文本。<br>The timeline text of one mutation.
        :rtype: str
        '''
        #突变符号（Mutation symbol）
        mutate_symbol: str = self.MUTATE_SYMBOL_ZH if self.locale == "zh_CN" else f" {self.MUTATE_SYMBOL_EN} "
        #突变时机（Mutation time）
        if "round" in mutation:
            mutation_time: int | str = mutation["round"]
        elif "time" in mutation:
            mutation_time = mutation["time"]
        else: #在本程序的语境下不可能执行此分支（Under this program's context, this branch can't be executed）
            raise TypeError("Mutation object should have either a round field or a time field.")
        time_str: str = f"（{mutation_time}）" if self.locale == "zh_CN" else f" ({mutation_time})"
        #选项（Option）
        option_str: str = self.export_option(mutation["option"], tier_map, elementName_id_map)
        #汇总（Summary）
        mutation_text: str = f"{mutate_symbol}{option_str}{time_str}"
        return mutation_text
    
    def export_option(self, option: Option, tier_map: dict[str, str | int], elementName_id_map: dict[str, str]) -> str:
        '''
        将一个独立选项导出为时间轴文本。<br>Export an individual option as timeline text.
        
        这个方法与`parse_option`方法互为逆运算。<br>This method is the inverse operation of `parse_option` method.
        
        :param option: 独立选项。<br>An individual option.
        
            一个独立选项包括独立位阶、识别码、取值和已选择等字段，但是不包含派生和突变字段。<br>An individual option includes tier, id, value and picked fields, but doesn't include derivation and mutation fields.
        :type option: Option
        :param tier_map: 位阶还原字典。<br>Tier restoration dictionary.
        
            在指定`useInternalName`属性为真时，如果用户需要返回位阶字符串，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, if the user needs to return the tier string, the user can provide a dictionary with identical keys and values.
        :type tier_map: dict[str, str | int]
        :param elementName_id_map: 从随机元素的代码到名称的映射字典。<br>A map from random elements' ids to names.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
            
            在指定`useInternalName`属性为真时，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, the user can provide a dictionary with identical keys and values.
        :type elementName_id_map: dict[str, str]
        :return: 独立选项的时间轴文本。<br>The timeline text of the individual option.
        :rtype: str
        '''
        #识别码（Identifier）
        elementId: str = option["id"]
        option_name: str = self.get_element_name(elementId, elementName_id_map)
        #位阶（Tier）
        option_rarity: Optional[str] = self.get_tier_name(option["tier"], tier_map) if "tier" in option else None
        option_tier_str: str = "" if option_rarity is None else f"{option_rarity}{self.hyphen}"
        #取值（Value）
        option_value: float = option.get("value", 0) #注意，没写数值的锻造器，其数值应当被认为是1。但是这里为了不让其显示，将第二个参数设置成0（Note that the value of anvils which don't write values out should be 1. However, in order not to display it, the second parameter is set to 0）
        option_value_str: str = "" if option_value == 0 else f"（{option_value}）" if self.locale == "zh_CN" else f" ({option_value})"
        #重随标记（Reroll symbol）
        option_rerolled: bool = option.get("rerolled", False)
        option_rerolled_str: str = "" if not option_rerolled else "（↻）" if self.locale == "zh_CN" else " (↻)"
        #已选择标记（Picked symbol）
        option_picked: bool = option.get("picked", False)
        option_picked_str: str = "" if not option_picked else "（√）" if self.locale == "zh_CN" else " (√)"
        #突变（Mutation）
        mutations: Optional[list[Mutation]] = option.get("mutation")
        mutations_text: str = ""
        if mutations is not None:
            for mutation in mutations:
                mutation_text: str = self.export_mutation(mutation, tier_map, elementName_id_map)
                mutations_text += mutation_text
        #汇总（Summary）
        option_text: str = f"{option_tier_str}{option_name}{option_value_str}{option_rerolled_str}{option_picked_str}{mutations_text}"
        return option_text
    
    def export_option_tree(self, option: Option, tier_map: dict[str, str | int], elementName_id_map: dict[str, str]) -> str:
        '''
        将一个涉及重随或质变的选项导出为时间轴文本。<br>Export an option that may involve transmutation or mutation into a piece of timeline text.
        
        该方法通过对选项树执行前序遍历，逐个生成选项文本中的每一个独立选项，并用合适的关系符号连接。<br>This method performs a pre-order traversal of the option tree, generating each individual option in the option text one by one and connecting them with appropriate relation symbols.
        
        这个方法与`parse_option_tree`方法互为逆运算。<br>This method is the inverse operation of `parse_option_tree` method.
        
        :param option: 可能涉及重随或质变的选项。<br>An option that may involve transmutation or mutation.
        :type option: Option
        :param tier_map: 位阶还原字典。<br>Tier restoration dictionary.
        
            在指定`useInternalName`属性为真时，如果用户需要返回位阶字符串，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, if the user needs to return the tier string, the user can provide a dictionary with identical keys and values.
        :type tier_map: dict[str, str | int]
        :param elementName_id_map: 从随机元素的代码到名称的映射字典。<br>A map from random elements' ids to names.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
            
            在指定`useInternalName`属性为真时，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, the user can provide a dictionary with identical keys and values.
        :type elementName_id_map: dict[str, str]
        :return: 选项树的时间轴文本，包含质变和突变信息。<br>The timeline text of the option tree that may involve transmutation and mutation information.
        :rtype: str
        '''
        option_text: str = self.export_option(option, tier_map, elementName_id_map) #独立选项文本（Individual option text）
        separator: str = "+" if self.locale == "zh_CN" else " + "
        if "derivation" in option:
            derivation_text: str = separator.join(list(map(lambda x: self.export_option_tree(x, tier_map, elementName_id_map), option["derivation"])))
            option_text += f"→（{derivation_text}）" if self.locale == "zh_CN" else f" -> ({derivation_text})"
        return option_text
    
    def export_selection(self, selection: Selection, source_map: dict[str, str], tier_map: dict[str, str | int], elementName_id_map: dict[str, str], index: tuple[int, int]) -> str:
        '''
        将一段选择数据导出为时间轴文本。<br>Export a piece of selection data into the timeline text.
        
        :param selection: 选择数据。<br>A piece of selection data.
        :type selection: Selection
        :param source_map: 来源还原字典。键是内部名称，值是本地化文本。<br>Source restoration dictionary. The key is the internal name, and the value is the localized text.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
        :type source_map: dict[str, str]
        :param tier_map: 位阶还原字典。<br>Tier restoration dictionary.
        
            在指定`useInternalName`属性为真时，如果用户需要返回位阶字符串，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, if the user needs to return the tier string, the user can provide a dictionary with identical keys and values.
        :type tier_map: dict[str, str | int]
        :param elementName_id_map: 从随机元素的代码到名称的映射字典。<br>A map from random elements' ids to names.
        
            注意，该参数应根据语言以及是否使用内部名称进行动态调整。<br>Note that this parameter should be adjusted dynamically according to the language and whether internal names are used.
            
            在指定`useInternalName`属性为真时，用户可以提供一个键值完全相同的字典。<br>When the `useInternalName` attribute is set to True, the user can provide a dictionary with identical keys and values.
        :type elementName_id_map: dict[str, str]
        :param index: 选择行为的索引。如果未指定，则导出的时间轴文本中不包含索引。<br>The index of the selection behavior. If it's not specified, then the exported timeline text won't include the index information.
        :type index: tuple[int, int]
        :return: 选择行为的时间轴文本，包含质变和突变信息。<br>The timeline text of the selection behavior.
        :rtype: str
        '''
        #序号（Index）
        group_index, screen_index = index
        index_str: str = f"（{group_index}-{screen_index}）" if self.locale == "zh_CN" else f"({group_index}-{screen_index}) "
        #来源（Source）
        sourceKey: str = selection["source"]
        source: str = sourceKey if self.useInternalName else source_map[sourceKey]
        source_str: str = f"（{source}）" if self.locale == "zh_CN" else f"({source}) "
        #位阶（Tier）
        rarity: Optional[str] = self.get_tier_name(selection["tier"], tier_map) if "tier" in selection else None
        selection_tier_str: str = "" if rarity is None else f"（{rarity}）" if self.locale == "zh_CN" else f"({rarity}) "
        #重随标记（Reroll symbol）
        selection_rerolled: bool = selection.get("rerolled", False)
        selection_rerolled_str: str = "" if not selection_rerolled else "（↻）" if self.locale == "zh_CN" else "(↻) "
        #选项部分（Option part）
        separator: str = self.separator
        if self.locale == "en_US":
            separator += " "
        options_text: str = separator.join(list(map(lambda x: self.export_option_tree(x, tier_map, elementName_id_map), selection["selections"])))
        #汇总（Summary）
        record: str = f"{index_str}{source_str}{selection_tier_str}{selection_rerolled_str}{options_text}"
        return record

class LoLRandomElementSequence:
    VALID_TIERS_STR: set[str] = {"Silver", "Gold", "Prismatic", "Sheenglow"} #存储所有合法的位阶（Store all valid tiers）
    VALID_TIERS_INT: set[int] = {0, 1, 2, 4}
    TIER_MAP: dict[int, str] = {0: "Silver", 1: "Gold", 2: "Prismatic", 4: "Sheenglow"} #用于读取文件时处理整数类型的稀有度（Used to handle the rarity of integer type from a file）
    VALID_TYPES: dict[Any, list[str]] = {tier: list() for tier in VALID_TIERS_STR} #存储所有合法的随机元素类型（Store all valid random element types）
    TIER_STRINGTABLE: Stringtable = {
        "Silver": {
            "en_US": "Silver",
            "zh_CN": "白银阶"
        },
        "Gold": {
            "en_US": "Gold",
            "zh_CN": "黄金阶"
        },
        "Prismatic": {
            "en_US": "Prismatic",
            "zh_CN": "棱彩阶"
        },
        "Sheenglow": {
            "en_US": "SheenGlow",
            "zh_CN": "晶耀阶"
        }
    }
    TIER_CASE_MAP: dict[str, str] = {key.lower(): key for key in VALID_TIERS_STR}
    SELECTION_FIELD_ORDER: dict[str, list[str]] = {"Selection": ["action", "tier", "rerolled", "reroll", "selections", "source"], "Option": ["tier", "id", "modifierId", "value", "upgrade", "isAbilityAugment", "spellId", "picked", "rerolled", "reroll", "derivation", "mutation"]} #选择行为数据的期望键序（Expected key order of selection behavior data）
    
    def __init__(self) -> None:
        '''
        一个处理英雄联盟中采用Rogue-like思想的游戏模式中的部分随机元素的统计序列的基类，包括斗魂竞技场和海克斯大乱斗。<br>A base class that handles the sequence of some random elements in Rogue-like game modes in League of Legends, including Arena and ARAM: Mayhem.
        
        目前支持的随机元素包括强化符文、装备锻造器和属性锻造器。<br>Currently supported random elements include augments, item anvils and stat anvils.
        '''
        self.counter_tier: dict[Optional[str], int] = {} #位阶计数器。中间变量，存储各位阶的选择界面出现的次数（Tier counter. An intermediate variable that stores the number of times that selection screens of each tier have appeared）
        self.sequence_tier: list[dict[Optional[str], int]] = [] #位阶序列。随着程序运行，存储各个时刻下的`self.counter_tier`（Tier sequence, which stores `self.counter_tier` at each point in time as the program runs）
        self.counter_supply: dict[str, dict[str, dict[str, int | float]]] = {} #卡面随机元素计数器。中间变量，存储特定时刻的卡面上看到的随机元素的数量和取值，不考虑质变结果。结构是位阶—名称—统计指标—统计值（Card-face random element counter. An intermediate variable that stores random element count at specific time visible on the cards, excluding transmutation results. The structure is tier - name - statistical indicator - statistics）
        self.sequence_supply: list[dict[str, dict[str, dict[str, int | float]]]] = [] #卡面随机元素时间序列。随着程序运行，存储各个时刻下的`self.counter_supply`（Card-face random element sequence, which stores `self.counter_supply` at each point in time as the program runs）
        self.counter_effective: dict[str, dict[str, dict[str, int | float]]] = {} #结算随机元素计数器。中间变量，存储特定时刻实际获得的随机元素的数量和取值，考虑质变结果。结构同上（Settlement random element counter. An intermediate variable that stores random element count actually obtained at specific time, considering transmutation results. The structure is the same as above
        self.sequence_effective: list[dict[str, dict[str, dict[str, int | float]]]] = [] #结算随机元素时间序列。随着程序运行，存储各个时刻下的`self.counter_effective`（Settlement random element sequence, which stores `self.counter_effective` at each point in time as the program runs）
        self.selections: list[Selection] = [] #用户经历过的所有选择界面（All selections the user has encountered）
        self.latest_selection: Selection = {"action": "", "tier": "", "selections": [], "rerolled": False, "reroll": 0, "source": ""} #初始化最近遇到的一次选择界面（Initialize the recently encountered selection）
    
    @property
    def snapshot_count(self) -> int:
        '''
        动态返回快照的数量。<br>Dynamically return the number of snapshots.
        
        注意：在刚刚构造一个子类的对象时，快照数量为1。<br>Note: When an object of a subclass is just constructed, the number of snapshots is 1.
        
        :return: 快照数量。逻辑上等于`self.sequence_supply`的长度。<br>The number of snapshots. Logically, it's equal to the size of `self.sequence_supply`.
        :rtype: int
        '''
        return len(self.sequence_supply)
    
    @property
    def selection_count(self) -> int:
        '''
        动态返回用户做出的选择次数。<br>Dynamically return the number of selections the user has made.
        
        在一个基类对象中，这个属性值应总是为0。<br>In an object of the base class, the value of this property should always be 0.
        
        :return: 用户的选择次数。逻辑上等于`self.selections`的长度。<br>The number of selections made by the user. Logically, it's equal to the size of `self.selections`.
        :rtype: int
        '''
        return len(self.selections)
    
    @classmethod
    def normalize_tier(cls, tier: int | str) -> str:
        '''
        将位阶转化成字符串类型并统一大小写。<br>Transform the tier into a string and unify its case.
        
        :param tier: 来自用户输入的位阶。<br>Tier from user input.
        :type tier: int | str
        :return: 标准化后的位阶。<br>Normalized tier.
        :rtype: str
        '''
        if isinstance(tier, int): #虽然内存中要求位阶必须是标准的字符串，但是用户在传入数据时可以用数字简单表示（Although tier is required to be standard strings in the memory, users may input a simple number）
            return cls.TIER_MAP[tier]
        else:
            return tier.lower().capitalize()
    
    def snapshot(self) -> None:
        '''
        将当前计数器添加到时间序列中。<br>Append the current counter to the end of the sequence.
        
        不应在基类中调用此方法。<br>Shouldn't call this method in the base class.
        '''
        self.sequence_tier.append(copy.deepcopy(self.counter_tier))
        self.sequence_supply.append(copy.deepcopy(self.counter_supply))
        self.sequence_effective.append(copy.deepcopy(self.counter_effective))
    
    @classmethod
    def verify_selection_record(cls, selection: Any, count_verify: int = 0) -> tuple[bool, str]:
        '''
        检查一条选择记录是否合法。<br>Check whether a selection record is legal.
        
        :param selection: 选择界面数据。<br>Selection screen data.
        
            相关要求见`increment`方法。<br>Refer to `increment` method for its requirements.
        :type selection: Selection
        :param count_verify: 选项数量校验。当用户传入的选项数量不对时，该方法将不会执行任何操作。默认是0，表示可接受任意数量的选项。<br>Option number verification. When there's a wrong number of options passed into this method, no operation will be performed. The default value is 0, which means any number of options are accepted.
        
            通常情况下，选择界面提供3个选项。但是在音乐大师 烬乐队的影响下，强化符文选择变成4个选项。<br>In normal cases, there're 3 options in a selection screen. But influenced by Maestro band, the augment selection has 4 options.
        :type count_verify: int
        :return: 一个二元组。<br>A two-tuple.
        
            - 选择记录是否合法。<br>Whether the selection record is legal.
            - 消息。<br>Message.
        :rtype: tuple[bool, str]
        '''
        #初始化返回值（Initialize the returned value）
        message: str = ""
        #格式校验（Format verification）
        isSelectionFormat, message = isSelection(selection)
        if not isSelectionFormat:
            return (False, message)
        #逻辑检验（Logic verification）
        ##位阶（Tier）
        if "tier" in selection and not selection["tier"] in cls.VALID_TIERS_STR | cls.VALID_TIERS_INT: #虽然内存中要求位阶必须是标准的字符串，但是用户在传入数据时可以用数字简单表示（Although tier is required to be standard strings in the memory, users may input a simple number）
            message = "不存在的选择界面位阶：%s。\nInvalid selection screen tier: %s." %(selection["tier"], selection["tier"])
            return (False, message)
        invalid_tier_struct: dict[int, str] = {} #存储不正确的选项位阶。键是不正确的选项的下标，值是位阶（Store the index of the options with invalid tier. Each key is the index of the invalid option, and each value is the tier）
        for i, value in enumerate(selection["selections"]):
            if "tier" in value and not value["tier"] in cls.VALID_TIERS_STR | cls.VALID_TIERS_INT:
                invalid_tier_struct[i] = value["tier"]
        if len(invalid_tier_struct) > 0:
            message = "不存在的选项位阶：\nInvalid option tiers:\n"
            for i, tier in invalid_tier_struct.items():
                message += f"  - [{i}] {tier}\n"
            return (False, message)
        ##选项数量（Number）
        if count_verify != 0 and len(selection["selections"]) != count_verify:
            message = "选项数量错误。应为%d，实际收到%d。\nWrong number of options. Expected %d, received %d." %(count_verify, len(selection["selections"]), count_verify, len(selection["selections"]))
            return (False, message)
        ##类型（Type）
        unidentified_elementTypes: list[str] = []
        for option in selection["selections"]:
            for path, node in OptionTreeUtils.preorder_traverse(option):
                node_tier: str = OptionTreeUtils.get_tier(option, path, selection_tier = selection.get("tier"))
                if isinstance(node_tier, int):
                    node_tier = cls.TIER_MAP[node_tier] #因为前面对位阶做过检验了，所以这里不需要担心键不存在的问题（Because the tier has been verified, there's no need to worry about the KeyError）
                if not option["id"].lower() in set(map(lambda x: x.lower(), cls.VALID_TYPES[node_tier])):
                    unidentified_elementTypes.append(option["id"])
        if len(unidentified_elementTypes) > 0:
            message = "以下选项不存在：\nOptions not found:\n" + str(unidentified_elementTypes).replace("'", '"')
            return (False, message)
        ##行为（Action）
        total_rerolled: int = sum(map(lambda x: x.get("rerolled", False), selection["selections"])) + selection.get("rerolled", False)
        total_picked: int = sum(map(lambda x: x.get("picked", False), selection["selections"]))
        if selection["action"] == "supply":
            if total_rerolled != 0:
                message = "选择行为错误。供应行为不应重随任何选项，实际重随%d个选项。\nWrong selection behavior. Supply action shouldn't have any option rerolled but received %d option(s) rerolled." %(total_rerolled, total_rerolled)
                return (False, message)
            if total_picked != 0:
                message = "选择行为错误。供应行为不应选择任何选项，实际选择%d个选项。\nWrong selection behavior. Supply action shouldn't have any option picked but received %d option(s) picked." %(total_picked, total_picked)
                return (False, message)
        elif selection["action"] == "reroll":
            if total_rerolled != 1:
                message = "选择行为错误。重随行为应重随1个选项，实际重随%d个选项。\nWrong selection behavior. Reroll action should have 1 option rerolled but received %d option(s) rerolled." %(total_rerolled, total_rerolled)
                return (False, message)
            if total_picked != 0:
                message = "选择行为错误。重随行为不应选择任何选项，实际选择%d个选项。\nWrong selection behavior. Reroll action shouldn't have any option picked but received %d option(s) picked." %(total_picked, total_picked)
                return (False, message)
        else:
            if total_rerolled != 0:
                message = "选择行为错误。选择行为不应有任何选项被重随过，实际重随%d个选项。\nWrong selection behavior. Select action shouldn't have any option rerolled but received %d option(s) rerolled." %(total_rerolled, total_rerolled)
                return (False, message)
            if total_picked != 1:
                message = "选择行为错误。选择行为应选择1个选项，实际选择%d个选项。\nWrong selection behavior. Expected 1 option selected but received %d option(s) selected." %(total_picked, total_picked)
                return (False, message)
        return (True, message)
    
    @classmethod
    def verify_selection_recordList(cls, records: Any) -> tuple[bool, str]:
        '''
        检查多条记录是否合法。<br>Check whether multiple selection records are legal.
        
        :param records: 选择记录列表。<br>Selection record list.
        
            相关要求见`extend`方法。<br>Refer to `extend` method for its requirements.
        :type records: list[tuple[str, Selection]]
        :return: 一个二元组。<br>A two-tuple.
        
            - 选择记录列表是否合法。<br>Whether the selection record list is legal.
            - 消息。<br>Message.
        :rtype: tuple[bool, str]
        '''
        #初始化返回值（Initialize the returned value）
        message: str = ""
        if not isinstance(records, list):
            message = "选择记录列表参数格式错误。\nSelection record list parameter format error."
            return (False, message)
        format_mismatch: list[tuple[int, Selection]] = []
        for i, record in enumerate(records):
            selection_legal, selection_message = cls.verify_selection_record(record)
            if not selection_legal:
                print(f"[{i}]", selection_message)
                format_mismatch.append((i, record))
        if len(format_mismatch) > 0:
            message += "以下选择记录的参数格式有误：\nThe following records have an incorrect format of parameters:\n"
            for i, record in format_mismatch:
                message += "[%d] %s\n" %(i, str(record).replace("'", '"'))
        return (len(format_mismatch) == 0, message)
    
    @classmethod
    def default_elementId_map(cls, elementId: str) -> str:
        '''
        默认的元素识别码映射方式。用于对来自用户输入的元素识别码进行大小写规范。<br>The default mapping method for element id. It's meant to normalize the case of element ids from user input.
        
        基类中的此方法直接返回原始字符串。它只是起占位作用。开发者应当在子类中模仿此方法定义相应的映射方法。<br>This method in the base class just returns the original string. It's just a dummy. The developer should define corresponding mapping method in the sub-class.
        
        在类的外部调用子类的元素识别码映射方法时，推荐用户调用另行定义的方法，而不是调用子类中用来覆盖基类的方法。<br>When the user is calling the elementId mapping method outside of the class, it's highly recommended that users call the separately defined method, instead of the sub-class method used to override the class method.
        
        例如，推荐用户使用`StatAnvilSequence.anvilId_map`而不是`StatAnvilSequence.default_elementId_map`。<br>For example, users are recommended to call `StatAnvilSequence.anvilId_map` instead of `StatAnvilSequence.default_elementId_map`.
        
        :param elementId: 元素识别码。<br>Element id.
        :type elementId: str
        :return: 标准化后的元素识别码。<br>Normalized element id.
        :rtype: str
        '''
        raise NotImplementedError("Method body not declared. Call this method in a sub-class instead.")
    
    def increment(self, selection: Selection, elementId_map: Optional[Callable[[str], str]] = None) -> int:
        '''
        递增计数器。<br>Increment the counter.
        
        该方法会校验用户的输入正确性。如果发现错误，则不执行任何操作。<br>This method verifies the correctness of the user input. If an error is found, then no operation will be performed.
        
        :param selection: 选择界面数据。<br>Selection screen data.
        
            格式（Schemas）：{"action": str, "tier": str, "selections": [{"tier": str, "id": str, "upgrade": bool, "picked": bool, "rerolled": bool, "value": float, "reroll": int}], "rerolled": bool, "reroll": int}
            - 所有字符串不区分大小写。<br>All strings are case insensitive.
            
            位阶有以下取值：<br>Tier has the following values:
            - 0 | "silver": 白银阶（Silver）
            - 1 | "gold": 黄金阶（Gold）
            - 2 | "prismatic": 棱彩阶（Prismatic）
            - 4 | "sheenglow": 晶耀阶（SheenGlow）
            - 该参数可同时接受整数或字符串类型。<br>This parameter accepts both an integer or a string.
        :type selection: dict[str, bool]
        :return: 状态码。<br>Status code.
        
            - 0: 导入成功。<br>Import succeeded.
            - 1: 导入失败。<br>Import failed.
        :rtype: int
        '''
        #参数预处理（Parameter pre-processing）
        if elementId_map is None:
            elementId_map = self.default_elementId_map
        #参数校验（Parameter verification）
        valid, message = self.verify_selection_record(selection)
        if not valid:
            print(message)
            return 1
        #准备一些标志（Prepare some flags）
        action: str = selection["action"]
        #标准化选择数据（Normalize the selection data）
        selection_norm: Selection = copy.deepcopy(selection)
        if "tier" in selection: #标准化选择界面位阶（Normalize the selection screen's tier）
            selection_tier = selection_norm["tier"] = self.normalize_tier(selection["tier"])
        else:
            selection_tier: Optional[str] = None
        #递增（Increment）
        if action == "supply":
            self.counter_tier[selection_tier] += 1
        for i, option in enumerate(selection["selections"]):
            rarity: int | str = option.get("tier", selection.get("tier", ""))
            tier: str = self.normalize_tier(rarity)
            if "tier" in selection["selections"][i]: #标准化选项位阶，但是仅在选项有位阶字段时（Normalize the option's tier, but only when the option data has the tier field）
                selection_norm["selections"][i]["tier"] = tier
            elementId: str = elementId_map(option["id"].lower())
            selection_norm["selections"][i]["id"] = elementId #标准化选项代码（Normalize the option's code）
            option_counter_supply: dict[str, int | float] = self.counter_supply[tier][elementId]
            option_counter_effective: dict[str, int | float] = self.counter_effective[tier][elementId]
            option_selected: bool = option.get("picked", False)
            option_upgrade: bool = option.get("upgrade", False)
            option_rerolled: bool = option.get("rerolled", False)
            option_value: float = option.get("value", 0)
            if not option_upgrade: #计数器不对升级强化符文进行统计（The counter doesn't count augments to level up）
                if action == "supply":
                    option_counter_supply["supplyCount"] += 1
                    option_counter_effective["supplyCount"] += 1
                elif action == "reroll":
                    if option_rerolled:
                        option_counter_supply["supplyCount"] += 1
                        option_counter_effective["supplyCount"] += 1
                else:
                    if option_selected:
                        option_counter_supply["selectCount"] += 1
                        option_counter_effective["selectCount"] += 1
                        if "derivation" in option: #不加这个条件会导致没有质变字段的选项会被加两次，因为它既是根结点也是叶结点（Without this condition, an option without "derivation" field will be added twice, for that option is counted as both a root node and a leaf node）
                            for leaf_path, leaf_option in OptionTreeUtils.leaf_traverse(option):
                                leaf_tier: str = OptionTreeUtils.get_tier(option, leaf_path, tier)
                                self.counter_effective[leaf_tier][leaf_option["id"]]["selectCount"] += 1
                                self.counter_effective[leaf_tier][leaf_option["id"]]["value"] = leaf_option.get("value", 0)
            # if action == "reroll" and option_rerolled: #计数器仍统计对升级强化符文的重随（The counter still count the rerolls of augments to level up）
            #     option_counter_supply["reroll"] -= 1
            #     option_counter_effective["reroll"] -= 1
            option_counter_supply["value"] = option_counter_effective["value"] = option_value
        self.snapshot() #将最近一次变动保存到序列中（Save the latest change into the sequence）
        self.latest_selection = selection_norm
        self.selections.append(self.latest_selection)
        return 0
    
    def extend(self, records: list[Selection], elementId_map: Optional[Callable[[str], str]] = None) -> int:
        '''
        批量导入多个选择界面。<br>Import multiple selection screens in batch.
        
        :param records: 选择界面列表。<br>Selection screen list.
        
            注意，一旦有一个选择界面出现问题，所有的选择界面都无法导入。<br>Note that if there's any erroneous selection screen, then no record will be imported.
        :type records: list[selection]
        :param elementId_map: 元素识别码映射函数，用于统一大小写。如果未指定，则使用类内指定的默认对应方式。<br>A element identifier map function used to unify the case. If it's not specified, then the default mapping defined in the class is used.
        :type elementId_map: Optional[Callable[[str], str]]
        :return: 状态码。<br>Status code.
        
            - 0: 导入成功。<br>Import succeeded.
            - 1: 导入失败。<br>Import failed.
        :rtype: int
        '''
        #参数预处理（Parameter pre-processing）
        if elementId_map is None:
            elementId_map = self.default_elementId_map
        #参数校验（Parameter verification）
        valid, message = self.verify_selection_recordList(records)
        if valid:
            for record in records:
                self.increment(record, elementId_map = elementId_map)
            return 0
        else:
            print(message)
            return 1
    
    def recall(self) -> None:
        '''
        返回上一个选择界面快照。<br>Revert to the last selection screen snapshot.
        '''
        if self.selection_count == 0:
            print("尚未做出选择。\nNo selection has been made.")
            return
        #准备一些标志（Prepare some flags）
        action: str = self.latest_selection["action"]
        #递减（Decrement）
        selection_tier: Optional[str] = self.latest_selection.get("tier")
        if action == "supply":
            self.counter_tier[selection_tier] -= 1
        for option in self.latest_selection["selections"]:
            tier: str = self.latest_selection.get("tier", option.get("tier", "")) #存储在内存中的位阶一定是字符串类型（The tier stored in memory must be a string）
            elementId: str = option["id"]
            option_counter_supply: dict[str, int | float] = self.counter_supply[tier][elementId]
            option_counter_effective: dict[str, int | float] = self.counter_effective[tier][elementId]
            option_selected: bool = option.get("picked", False)
            option_upgrade: bool = option.get("upgrade", False)
            option_rerolled: bool = option.get("rerolled", False)
            if not option_upgrade: #计数器不对升级强化符文进行统计（The counter doesn't count augments to level up）
                if action == "supply":
                    option_counter_supply["supplyCount"] -= 1
                    option_counter_effective["supplyCount"] -= 1
                elif action == "reroll":
                    if option_rerolled:
                        option_counter_supply["supplyCount"] -= 1
                        option_counter_effective["supplyCount"] -= 1
                else: #action == "select"
                    if option_selected:
                        option_counter_supply["selectCount"] -= 1
                        option_counter_effective["selectCount"] -= 1
                        for leaf_path, leaf_option in OptionTreeUtils.leaf_traverse(option):
                            leaf_tier: str = OptionTreeUtils.get_tier(option, leaf_path, tier)
                            self.counter_effective[leaf_tier][leaf_option["id"]]["selectCount"] -= 1
                            self.counter_effective[leaf_tier][leaf_option["id"]]["value"] = self.sequence_effective[-2][tier][leaf_option["id"]]["value"]
            # if action == "reroll" and option_rerolled: #计数器仍统计对升级强化符文的重随（The counter still count the rerolls of augments to level up）
            #     option_counter_supply["reroll"] += 1
            #     option_counter_effective["reroll"] += 1
            option_counter_supply["value"] = self.sequence_supply[-2][tier][elementId]["value"] #恢复到上一个快照的值（Restore to the value of the previous snapshot）
            option_counter_effective["value"] = self.sequence_effective[-2][tier][elementId]["value"]
        #后处理（Post processing）
        self.selections.pop(-1)
        self.latest_selection = {"action": "", "tier": "", "selections": [], "rerolled": False, "reroll": 0, "source": ""} if self.selection_count == 0 else self.selections[-1]
        self.sequence_tier.pop(-1)
        self.sequence_supply.pop(-1)
        self.sequence_effective.pop(-1)
        # self.counter_tier = copy.deepcopy(self.sequence_tier[-1]) #为了便于追踪同一内存地址，这里没有使用此简化代码，而是手动实现递增的逆运算（For the convenience of tracing the same memory address, here this simplified code isn't used. Instead, a reserve operation is implemented manually above）
        # self.counter_supply = copy.deepcopy(self.sequence_supply[-1])
        # self.counter_effective = copy.deepcopy(self.sequence_effective[-1])
    
    def restore(self, index: int = -2) -> None:
        '''
        将对象恢复到某个快照所在状态。<br>Restore the object to some snapshot.
        
        :param index: 快照下标。取值范围是`[-self.snapshot_count, self.snapshot_count - 1]`内的整数。<br>The index of the snapshot. Should be within `[-self.snapshot_count, self.snapshot_count - 1]` range.
        
            如果未指定，则撤销最近一次选择。<br>If it's not specified, then revert the latest selection.
        :type index: int
        '''
        if self.selection_count == 0:
            print("尚未做出选择。\nNo selection has been made.")
            return
        if index < - self.snapshot_count or index >= self.snapshot_count:
            print("下标越界。\nIndex out of bounds.")
            return
        #确定撤回几次选择（Determine the number of recalls）
        if index < 0:
            recall_count: int = -1 - index
        else:
            recall_count = self.snapshot_count - 1 - index
        #恢复快照（Restore to the snapshot）
        for _ in range(recall_count):
            self.recall()
    
    def reset(self) -> None:
        '''
        重置时间序列和计数器。<br>Reset the sequence and the counter.
        
        不应在基类中调用此方法。<br>Shouldn't call this method in the base class.
        '''
        for tier in self.counter_tier:
            self.counter_tier[tier] = 0
        for countDict in self.counter_supply.values():
            for elementType in countDict:
                countDict[elementType]["supplyCount"] = 0
                countDict[elementType]["selectCount"] = 0
                countDict[elementType]["value"] = 0
        for countDict in self.counter_effective.values():
            for elementType in countDict:
                countDict[elementType]["supplyCount"] = 0
                countDict[elementType]["selectCount"] = 0
                countDict[elementType]["value"] = 0
        self.sequence_tier.clear()
        self.sequence_supply.clear()
        self.sequence_effective.clear()
        self.snapshot()
        self.selections.clear()
        self.latest_selection = {"action": "", "tier": "", "selections": [], "rerolled": False, "reroll": 0, "source": ""}
    
    def parse(self, timeline_text: str, useInternalName: bool = False, locale: Locale = "zh_CN") -> None:
        '''
        从一段时间轴文本中加载随机元素时间序列信息。<br>Load random element sequence from a piece of timeline text.
        
        :param timeline_text: 时间轴文本。<br>Timeline text.
        
            示例见`export_timeline`方法。<br>See `export_timeline` method for an example.
        :type timeline_text: str
        :param useInternalName: 是否将随机元素的标识符识别为内部代码。默认为假。<br>Whether to identify the random element as an internal code. False by default.
        
            当指定该参数为真时，用户需要输入随机元素的简写。例如：AH。<br>When this parameter is specified as True, the user needs to input the abbreviation of random elements. For example: AH.
            
            当指定该参数为假时，用户需要输入随机元素的全称。例如：技能急速碎片。<br>When this parameter is specified as False, the user needs to input the whole name of random elements. For example: Ability Haste Shard.
        :type useInternalName: bool
        :param locale: 时间轴文本的语言文化代码。决定使用哪个正则表达式来识别位阶和随机元素类型。<br>Language code of the timeline text, which determines which regular expression will be used to identify tier and random element type.
        :type locale: Literal["en_US", "zh_CN"]
        '''
        raise NotImplementedError("Method body not declared. Call this method in a sub-class instead.")
    
    @classmethod
    def canonicalize_option(cls, option: Option) -> dict[str, Any]: #这里没有把返回类型写成`Option`，因为那样的话严格的类型检查模式会报错（Here the return type isn't written as `Option`, but in that way the strict type checking mode will give an error）
        '''
        将选项的键按照期望的顺序排列。<br>Order the keys of option data in a pre-defined order.
        
        :param option: 选项数据。<br>Option data.
        :type option: Option
        :return: 键排好序的独立选项数据。<br>Option data whose keys are ordered.
        :rtype: Option
        '''
        order: list[str] = cls.SELECTION_FIELD_ORDER["Option"]
        keys: list[str] = [key for key in order if key in option] + sorted(key for key in option if not key in order)
        derivation_canonicalized: list[dict[str, Any]] = list(map(cls.canonicalize_option, option.get("derivation", [])))
        return {key: derivation_canonicalized if key == "derivation" else option[key] for key in keys}
    
    @classmethod
    def canonicalize_selection(cls, selection: Selection) -> dict[str, Any]:
        '''
        将选择行为数据中的键及其选项的键按照期望的顺序排列。<br>Order the keys of selection data and the keys of its option data in a pre-defined order.
        
        :param selection: 选择行为数据。<br>Selection behavior data.
        :type selection: Selection
        :return: 键排好序的选择行为数据。<br>Selection data whose keys are ordered.
        :rtype: Selection
        '''
        order: list[str] = cls.SELECTION_FIELD_ORDER["Selection"]
        keys: list[str] = [key for key in order if key in selection] + sorted(key for key in selection if not key in order)
        selections_canonicalized: list[dict[str, Any]] = list(map(cls.canonicalize_option, selection["selections"]))
        return {key: selections_canonicalized if key == "selections" else selection[key] for key in keys}
    
    def export_timeline(self, useInternalName: bool = False, useIntegerTier: bool = False, locale: Locale = "zh_CN") -> str:
        '''
        将随机元素时间序列导出为适用于时间轴文本文档中的字符串。<br>Export the random element sequence into a long string used in a timeline text file.
        
        例如：（1）（属性叠属性！）（白银阶）穿甲碎片、攻击速度碎片、生命值碎片（√）<br>For example: (1) (Stats on Stats!) (Silver) Lethality Shard, Attack Speed Shard, Health Shard (√)
        
        需要指出，这个方法和`parse`方法互为逆运算。<br>It's worthy of a note that this method is an inverse operation of `parse` method.
        
        :param useInternalName: 是否将随机元素的标识符识别为内部代码。默认为假。<br>Whether to identify the random element as an internal code. False by default.
        
            当指定该参数为真时，将随机元素导出为简写。例如：AH。<br>When this parameter is specified as True, random elements will be exported in abbreviated form. For example: AH.
            
            当指定该参数为假时，将随机元素导出为全名。例如：技能急速碎片。<br>When this parameter is specified as False, random elements will be exported into whole names. For example: Ability Haste Shard.
        :type useInternalName: bool
        :param useIntegerTier: 在将位阶导出为内部代码时，是否使用整数来表示。默认为假。<br>When tiers are exported into internal code, whether to represent them as integers. False by default.
        
            这个参数只在`useInternalName`参数指定为真时才发挥作用。<br>Only when `useInternalName` parameter is set to True will this parameter make a difference.
        :type useIntegerTier: bool
        :param locale: 时间轴文本的语言文化代码。<br>Language code of the timeline text.
        :type locale: Literal["en_US", "zh_CN"]
        :return: 随机元素时间轴字符串。<br>A random element timeline string.
        :rtype: str
        '''
        raise NotImplementedError("Method body not declared. Call this method in a sub-class instead.")
    
    def copy_counter_PR(self, useEffectiveCount: bool = False, begIndex: int = 0, mode: str = "cherry", res: str = "1920x1080") -> None:
        '''
        将随机元素序列快照复制到剪贴板中。此时可在Premiere Pro软件的文本框中粘贴排版后的随机元素快照文本。<br>Copy a random element snapshot into clipboard. Now, users can paste the typeset random element snapshot text into the text box in Premiere Pro application.
        
        由于PR剪贴板的参数太过复杂，用户应当根据自身需求修改该函数的主体。可参考《属性锻造器时间序列处理》Jupyter笔记本。<br>Since parameters PR clipboard are way too complex, users should modify this function's body based on personal demands. Users may refer to "属性锻造器时间序列处理.ipynb".
        
        :param useEffectiveCount: 是否统计实际有效的随机元素数量。默认为假。<br>Whether to count the actually effective random element count. False by default.
        
            相比供应的随机元素，实际有效的随机元素还包括转变后的随机元素。<br>Compared to the supplied random elements, the effective random elements additionally include those after transformation.
            
            如果只想要统计卡面上出现的随机元素数量，则应将此参数设置为假。<br>To only count the number of random elements visible on the card, this parameter should be set to False.
        :type useEffectiveCount: bool
        :param mode: 游戏模式。决定要导出的随机元素字段。包含以下取值：<br>Game mode, which determines the random element fields to export. It supports the following values:
        
            - cherry: （☆）斗魂竞技场。<br>Arena.
            - kiwi: 海克斯大乱斗。<br>ARAM: Mayhem.
        :type mode: Literal["cherry", "kiwi"]
        :param begIndex: 遍历快照的起始索引。默认为0。<br>The beginning index to traverse the snapshots. 0 by default.
        
            当程序因异常而退出或者用户误操作时，这个参数能帮助快速进展到最新的状态。<br>When the program exits due to an exception or the user has made a mistake, this parameter is very helpful to quickly progress to the latest status.
        :type begIndex: int
        :param res: 视频分辨率。决定字号和制表位排版。<br>Video resolution, which determines the font size and the layout optimization strategy regarding the number of tabs.
        
            支持以下分辨率：<br>The following resolutions are supported:
            - 1080P: 1920 × 1080
            - 2K: 2560 × 1440
        :type res: Literal["1920x1080", "2560x1440"]
        '''
        raise NotImplementedError("Method body not declared. Call this method in a sub-class instead.")
    
    def export_counter(self, useEffectiveCount: bool = False, mode: str = "cherry") -> str:
        '''
        将随机元素时间序列中的各个时刻的计数导出为一张表格。<br>Export the count at each point in the random element sequence into a table.
        
        这个表格曾计划用于通过CompsFromSpreadsheet插件导入Adobe After Effects软件中，从而批量创建计数器快照剪辑。但是，因为该插件不支持设置复杂的文本格式，所以目前没有用到这个方法。<br>This table had intended to be exported into Adobe After Effects software by CompsFromSpreadsheet plugin to create counter snapshot clips in batches. However, because this plugin doesn't support complex text format, currently this method isn't put to use.
        
        :param useEffectiveCount: 是否统计实际有效的随机元素数量。默认为假。<br>Whether to count the actually effective random element count. False by default.
        
            相比供应的随机元素，实际有效的随机元素还包括转变后的随机元素。<br>Compared to the supplied random elements, the effective random elements additionally include those after transformation.
            
            如果只想要统计卡面上出现的随机元素数量，则应将此参数设置为假。<br>To only count the number of random elements visible on the card, this parameter should be set to False.
        :type useEffectiveCount: bool
        :param mode: 游戏模式。决定要导出的随机元素字段。包含以下取值：<br>Game mode, which determines the random element fields to export. It supports the following values:
        
            - cherry: （☆）斗魂竞技场。<br>Arena.
            - kiwi: 海克斯大乱斗。<br>ARAM: Mayhem.
        :type mode: Literal["cherry", "kiwi"]
        :return: 用制表位分隔的文本。<br>Text delimited by tab characters.
        :rtype: str
        '''
        raise NotImplementedError("Method body not declared. Call this method in a sub-class instead.")

class StatAnvilSequence(LoLRandomElementSequence):
    VALID_SILVER_TYPES: list[str] = ["AH", "AD", "AP", "Hybrid2", "AM", "MR", "Hybrid3", "HP", "AS", "Hybrid1", "CSC", "LTH", "MRPF", "Random"]
    VALID_GOLD_TYPES: list[str] = ["AH", "AD", "AP", "Hybrid2", "AM", "MR", "Hybrid3", "HP", "AS", "Hybrid1", "CSC", "LTH", "MRPF", "Random", "ShardBladeAnvils"]
    VALID_PRISMATIC_TYPES: list[str] = ["MS", "HPSZ", "CSD", "OMV", "TNC", "HSP", "AMP", "MRPP", "Gold", "GoldRoundLoss", "Pristine", "UpgradeShards"]
    VALID_TYPES: dict[str, list[str]] = {"Silver": VALID_SILVER_TYPES, "Gold": VALID_GOLD_TYPES, "Prismatic": VALID_PRISMATIC_TYPES} #之所以设置成列表而不是集合，是为了保证输出排版时的有序性（The reason why each value is a list instead of a set is to ensure the output is organized）
    VALID_SOURCES: list[str] = [".", "Items/6032", "Items/220008", "Items/220009", "Items/220010", "Items/220011", "Maps/Shipping/Map30/AugmentTags/PrismaticEgg", "Maps/Shipping/Map30/AugmentTags/Stats", "Maps/Shipping/Map30/AugmentTags/StatsOnStats", "Maps/Shipping/Map30/AugmentTags/StatsOnStatsOnStats", "Maps/Shipping/Map30/AugmentTags/CraftingPrisStatAnvil", "Maps/Shipping/Map30/AugmentTags/GainStatAnvil", "Maps/Shipping/Map30/AugmentTags/GoHAbstainFromPower", "Maps/Shipping/Map30/AugmentTags/GoHCravingForPower", "Maps/Shipping/Map30/AugmentTags/GoHCompulsionForPower", "Maps/ModeSpecificData/Augments/DustToDiamonds", "Maps/ModeSpecificData/Augments/ARAM_StatsOnStatsOnStats", "Maps/ModeSpecificData/Augments/ARAM_StatsOnStats", "Maps/ModeSpecificData/Augments/ARAM_Stats", "{d8f6a848}", "Maps/Shipping/Map30/GuestOfHonor/Draven", "Maps/Shipping/Map30/GuestOfHonor/Swain", "Maps/Shipping/Map30/GuestOfHonor/Atakhan", "Maps/Shipping/Map30/GuestOfHonor/Fiddlesticks", "Maps/Shipping/Map30/GuestOfHonor/Kayle", "Maps/Shipping/Map30/GuestOfHonor/Locke", "{a241b299}"]
    # STAT_ANVIL_SNAPSHOT_TEMPLATE: dict[str, dict[str, dict[str, int | float]]] = {tier: {anvilType: {"supplyCount": 0, "selectCount": 0, "value": 0} for anvilType in VALID_TYPES[tier]} for tier in LoLRandomElementSequence.VALID_TIERS_STR} #NameError: name 'VALID_TYPES' is not defined
    STAT_ANVIL_SNAPSHOT_TEMPLATE: dict[str, dict[str, dict[str, int | float]]] = {}
    for _tier in LoLRandomElementSequence.VALID_TIERS_STR:
        if _tier in VALID_TYPES:
            STAT_ANVIL_SNAPSHOT_TEMPLATE[_tier] = {_anvilType: {"supplyCount": 0, "selectCount": 0, "value": 0} for _anvilType in VALID_TYPES[_tier]}
    ANVILSOURCE_STRINGTABLE: Stringtable = {
        ".": {
            "en_US": "Default",
            "zh_CN": "默认"
        },
        "Items/6032": {
            "en_US": "Stat Bonus",
            "zh_CN": "属性加成",
        },
        "Items/220008": {
            "en_US": "Anvil Voucher",
            "zh_CN": "锻造器兑换券"
        },
        "Items/220009": {
            "en_US": "Gold Stat Anvil Voucher",
            "zh_CN": "黄金阶属性锻造器兑换券"
        },
        "Items/220010": {
            "en_US": "Prismatic Stat Voucher",
            "zh_CN": "棱彩阶属性锻造器兑换券"
        },
        "Items/220011": {
            "en_US": "Bravery Voucher",
            "zh_CN": "勇敢举动兑换券"
        },
        "Maps/Shipping/Map30/AugmentTags/PrismaticEgg": {
            "en_US": "Prismatic Egg",
            "zh_CN": "棱彩蛋"
        },
        "Maps/Shipping/Map30/AugmentTags/Stats": {
            "en_US": "Stats!",
            "zh_CN": "属性！"
        },
        "Maps/Shipping/Map30/AugmentTags/StatsOnStats": {
            "en_US": "Stats on Stats!",
            "zh_CN": "属性叠属性！"
        },
        "Maps/Shipping/Map30/AugmentTags/StatsOnStatsOnStats": {
            "en_US": "Stats on Stats on Stats!",
            "zh_CN": "属性叠属性叠属性！"
        },
        "Maps/Shipping/Map30/AugmentTags/CraftingPrisStatAnvil": {
            "en_US": "Gain A Prismatic Stat Anvil",
            "zh_CN": "获得一个棱彩阶属性锻造器"
        },
        "Maps/Shipping/Map30/AugmentTags/GainStatAnvil": {
            "en_US": "Gain Stat Anvil",
            "zh_CN": "获得属性锻造器"
        },
        "Maps/Shipping/Map30/AugmentTags/GoHAbstainFromPower": {
            "en_US": "Abstain from Power",
            "zh_CN": "戒绝权力"
        },
        "Maps/Shipping/Map30/AugmentTags/GoHCravingForPower": {
            "en_US": "Craving for Power",
            "zh_CN": "渴望权力"
        },
        "Maps/Shipping/Map30/AugmentTags/GoHCompulsionForPower": {
            "en_US": "Compulsion for Power",
            "zh_CN": "强求权力"
        },
        "Maps/ModeSpecificData/Augments/DustToDiamonds": {
            "en_US": "Dust to Diamonds",
            "zh_CN": "变废为宝"
        },
        "Maps/ModeSpecificData/Augments/ARAM_StatsOnStatsOnStats": {
            "en_US": "Stats on Stats on Stats!",
            "zh_CN": "属性叠属性叠属性！"
        },
        "Maps/ModeSpecificData/Augments/ARAM_StatsOnStats": {
            "en_US": "Stats on Stats!",
            "zh_CN": "属性叠属性！"
        },
        "Maps/ModeSpecificData/Augments/ARAM_Stats": {
            "en_US": "Stats!",
            "zh_CN": "属性！"
        },
        "{d8f6a848}": {
            "en_US": "Hone Shardblade",
            "zh_CN": "打磨碎片之刃"
        },
        "Maps/Shipping/Map30/GuestOfHonor/Draven": {
            "en_US": "Risky Show",
            "zh_CN": "冒险秀"
        },
        "Maps/Shipping/Map30/GuestOfHonor/Swain": {
            "en_US": "Demonic Ascension",
            "zh_CN": "恶魔升华"
        },
        "Maps/Shipping/Map30/GuestOfHonor/Atakhan": {
            "en_US": "Atakhan's Bounty",
            "zh_CN": "厄塔汗的悬赏"
        },
        "Maps/Shipping/Map30/GuestOfHonor/Fiddlesticks": {
            "en_US": "A Harmless Scarecrow",
            "zh_CN": "巫骇草人"
        },
        "Maps/Shipping/Map30/GuestOfHonor/Kayle": {
            "en_US": "Divine Ascent",
            "zh_CN": "登神长阶"
        },
        "Maps/Shipping/Map30/GuestOfHonor/Locke": {
            "en_US": "Soul Unbound",
            "zh_CN": "灵魂跃迁"
        },
        "{a241b299}": {
            "en_US": "True Damage",
            "zh_CN": "真实伤害"
        }
    }
    ANVILTYPE_STRINGTABLE: Stringtable = {
        "AH": {
            "en_US": "Ability Haste Shard",
            "zh_CN": "技能急速碎片"
        },
        "AD": {
            "en_US": "Attack Damage Shard",
            "zh_CN": "攻击力碎片"
        },
        "AP": {
            "en_US": "Ability Power Shard",
            "zh_CN": "法术强度碎片"
        },
        "AM": {
            "en_US": "Armor Shard",
            "zh_CN": "护甲碎片"
        },
        "MR": {
            "en_US": "Magic Resist Shard",
            "zh_CN": "魔法抗性碎片"
        },
        "HP": {
            "en_US": "Health Shard",
            "zh_CN": "生命值碎片"
        },
        "AS": {
            "en_US": "Attack Speed Shard",
            "zh_CN": "攻击速度碎片"
        },
        "CSC": {
            "en_US": "Critical Strike Shard",
            "zh_CN": "暴击碎片"
        },
        "LTH": {
            "en_US": "Lethality Shard",
            "zh_CN": "穿甲碎片"
        },
        "MRPF": {
            "en_US": "Fixed Magic Penetration Shard", #这里为了方便后续可能的字典键值颠换，特意将其与MRPP的字符串区分开来。在读取用户输入或者导出数据时，应当针对这两个锻造器类型进行特殊处理（To facilitate any potential future swapping of dictionary keys and values, this string is explicitly distinguished from the MRPP strings. When the program reads user input or exports data, special handling should be implemented for these two anvil types）
            "zh_CN": "固定法术穿透碎片"
        },
        "MS": {
            "en_US": "Move Speed Shard",
            "zh_CN": "移动速度碎片"
        },
        "HPSZ": {
            "en_US": "Health and Size Shard",
            "zh_CN": "生命值与体型碎片"
        },
        "CSD": {
            "en_US": "Critical Damage Shard",
            "zh_CN": "暴击伤害碎片"
        },
        "OMV": {
            "en_US": "Omnivamp Shard",
            "zh_CN": "全能吸血碎片"
        },
        "TNC": {
            "en_US": "Tenacity Shard",
            "zh_CN": "韧性碎片"
        },
        "HSP": {
            "en_US": "Heal & Shield Power Shard",
            "zh_CN": "治疗与护盾强度碎片"
        },
        "AMP": {
            "en_US": "Armor Penetration Shard",
            "zh_CN": "护甲穿透碎片"
        },
        "MRPP": {
            "en_US": "Pencentage Magic Penetration Shard",
            "zh_CN": "百分比法术穿透碎片"
        },
        "Hybrid1": {
            "en_US": "Swiftness Shard",
            "zh_CN": "迅捷碎片"
        },
        "Hybrid2": {
            "en_US": "Might Shard",
            "zh_CN": "力量碎片"
        },
        "Hybrid3": {
            "en_US": "Unbreakable Shard",
            "zh_CN": "坚不可摧碎片"
        },
        "Random": {
            "en_US": "Two Random Shards",
            "zh_CN": "两个随机碎片"
        },
        "Gold": {
            "en_US": "Fortune Shard",
            "zh_CN": "好运碎片"
        },
        "GoldRoundLoss": {
            "en_US": "Care Package",
            "zh_CN": "关爱包裹"
        },
        "Pristine": {
            "en_US": "Shardholder Value Shard",
            "zh_CN": "碎片增幅碎片"
        },
        "UpgradeShards": {
            "en_US": "Shardholder Value Shard 2",
            "zh_CN": "碎片增幅碎片2"
        },
        "ShardBladeAnvils": {
            "en_US": "Hone Shardblade",
            "zh_CN": "打磨碎片之刃"
        }
    }
    ANVILSOURCE_CASE_MAP: dict[str, str] = {key.lower(): key for key in VALID_SOURCES} #注意：斗魂竞技场和海克斯大乱斗的叠属性强化符文的主键不同，但是本地化名称完全相同。这是一个无关紧要的二义性（Note: The keys of stats augments are different between Arena and ARAM: Mayhem. However, they share the same localized names between the two modes. This is an unimportant ambiguity）
    ANVILTYPE_CASE_MAP: dict[str, str] = {key.lower(): key for value in STAT_ANVIL_SNAPSHOT_TEMPLATE.values() for key in value} #用户输入的时候允许忽略大小写，在方法内部还原大小写（The user input is case sensitive. Restore the case inside this method）
    
    def __init__(self) -> None:
        '''
        初始化一个属性锻造器时间序列对象。<br>Initialize a `StatAnvilSequence` object.
        '''
        super().__init__()
        self.counter_tier: dict[Optional[str], int] = {None: 0} | {key: 0 for key in self.VALID_TIERS_STR}
        self.counter_supply: dict[str, dict[str, dict[str, int | float]]] = copy.deepcopy(self.STAT_ANVIL_SNAPSHOT_TEMPLATE) #深复制防止修改模板常量字典（Deep copy avoids changing the template constant dictionary）
        self.counter_effective: dict[str, dict[str, dict[str, int | float]]] = copy.deepcopy(self.STAT_ANVIL_SNAPSHOT_TEMPLATE)
        self.snapshot() #在该类对象初始化时立即拍一次快照（Take the first snapshot right when an object of this class is initialized）
    
    @classmethod
    def anvilId_map(cls, anvilId: str) -> str: #为了使得子类有配套的文档字符串，并引导外部调用，特定义此方法（This method is defined to make sure the method in the sub-class has suited DocString and to facilitate external call）
        '''
        规范来自用户输入的锻造器代码的大小写。<br>Standardize the case of the anvilId from user input.
        
        :param anvilId: 锻造器代码。参见此类的`VALID_TYPES`属性。<br>Anvil id. Refer to the `VALID_TYPES` attribute of this class for the detail.
        :type anvilId: str
        :return: 标准化后的锻造器代码。<br>Normalized anvil id.
        :rtype: str
        '''
        return cls.ANVILTYPE_CASE_MAP[anvilId.lower()]
    
    @classmethod
    def default_elementId_map(cls, elementId: str) -> str:
        return cls.anvilId_map(elementId)
    
    def increment_statanvil(self, selection: Selection) -> int:
        '''
        递增属性锻造器计数器。<br>Increment stat anvil counters.
        
        该方法会校验用户的输入正确性。如果发现错误，则不执行任何操作。<br>This method verifies the correctness of the user input. If an error is found, then no operation will be performed.
        
        :param selection: 属性锻造器选择界面数据。格式见基类的递增方法。<br>Stat anvil selection screen data. Refer to the `increment` method in the base class for the schemas.
        
            锻造器类型列举如下：（这里不区分位阶。）<br>All anvil types are listed below: (Here we don't consider tiers.)
            - AH: 技能急速碎片（Ability Haste Shard）
            - AD: 攻击力碎片（Attack Damage Shard）
            - AP: 法术强度碎片（Ability Power Shard）
            - AM: 护甲碎片（Armor Shard）
            - MR: 魔法抗性碎片（Magic Resist Shard）
            - HP: 生命值碎片（Health Shard）
            - AS: 攻击速度碎片（Attack Speed Shard）
            - CSC: 暴击碎片（Critical Strike Shard）
            - LTH: 穿甲碎片（Lethality Shard）
            - MRPF: 固定法术穿透碎片（Fixed Magic Penetration Shard）
            - MS: 移动速度碎片（Move Speed Shard）
            - HPSZ: 生命值与体型碎片（Health and Size Shard）
            - CSD: 暴击伤害碎片（Critical Damage Shard）
            - OMV: 全能吸血碎片（Omnivamp Shard）
            - TNC: 韧性碎片（Tenacity Shard）
            - HSP: 治疗与护盾强度碎片（Heal & Shield Power Shard）
            - AMP: 护甲穿透碎片（Armor Penetration Shard）
            - MRPP: 百分比法术穿透碎片（Pencentage Magic Penetration Shard）
            - Hybrid1: 迅捷碎片（Swiftness Shard）
            - Hybrid2: 力量碎片（Might Shard）
            - Hybrid3: 坚不可摧碎片（Unbreakable Shard）
            - Random: 两个随机碎片（Two Random Shards）
            - Gold: 好运碎片（Fortune Shard）
            - GoldRoundLoss: 关爱包裹（Care Package）
            - Pristine: 碎片增幅碎片（Shardholder Value Shard）
            - UpgradeShards: 碎片增幅碎片（Shardholder Value Shard）
            - ShardBladeAnvils: 打磨碎片之刃（Hone Shardblade）
        :type selection: dict[str, bool]
        :return: 状态码。<br>Status code.
        
            - 0: 导入成功。<br>Import succeeded.
            - 1: 导入失败。<br>Import failed.
        :rtype: int
        '''
        return self.increment(selection, elementId_map = self.anvilId_map)
    
    def parse(self, timeline_text: str, useInternalName: bool = False, locale: Locale = "zh_CN") -> None:
        #准备一些对应关系，用于规范用户输入的名称的大小写（Prepare some mappings to normalize the case of names from user input）
        TIER_MATCH_MAP: dict[str, str] = {value[locale].lower(): key for key, value in self.TIER_STRINGTABLE.items()} #从位阶的本地化文本到位阶代码的映射（The reflection from tier localized text to tier code）
        ANVILSOURCE_MATCH_MAP: dict[str, str] = {value[locale].lower(): key for key, value in self.ANVILSOURCE_STRINGTABLE.items()} #从属性锻造器来源本地化文本到来源主键的映射（The reflection from stat anvil source's localized text to source key）
        VALID_SOURCES: set[str] = set(self.ANVILSOURCE_CASE_MAP.keys()) if useInternalName else set(ANVILSOURCE_MATCH_MAP.keys())
        ANVILTYPE_MATCH_MAP: dict[str, str] = {value[locale].lower(): key for key, value in self.ANVILTYPE_STRINGTABLE.items()} #从属性锻造器类型本地化文本到类型代码的映射。注意到此时`ANVILTYPE_MATCH_MAP`键中含有“固定法术穿透碎片”和“百分比法术穿透碎片”两个键。这样的话，当用户输入这两个字符串作为属性锻造器的名称时，程序可以正确地将其转化为相应的锻造器代码（The reflection from stat anvil type localized text to type code. Note that here "Fixed Magic Penetration Shard" and "Percentage Magic Penetration Shard" exist in `ANVILTYPE_MATCH_MAP`. In that case, when the user inputs these two strings as the stat anvil's name, the program can correctly transform it into the correponding anvilId）
        #词法分析（Parse）
        parser: TimelineParser = TimelineParser("statanvil", locale = locale, useInternalName = useInternalName)
        selections: list[Selection] = []
        for i, selection_text in enumerate(timeline_text.splitlines()):
            status, selections_tmp, error = parser.parse_selection(
                selection_text.lower(),
                VALID_SOURCES,
                self.ANVILSOURCE_CASE_MAP if useInternalName else ANVILSOURCE_MATCH_MAP,
                set(map(lambda x: x.lower(), self.VALID_TIERS_STR)) | self.VALID_TIERS_INT if useInternalName else set(map(lambda x: x.lower(), TIER_MATCH_MAP.keys())),
                self.TIER_MAP | self.TIER_CASE_MAP if useInternalName else TIER_MATCH_MAP,
                set(self.ANVILTYPE_CASE_MAP.keys()) if useInternalName else set(ANVILTYPE_MATCH_MAP.keys()),
                self.ANVILTYPE_CASE_MAP if useInternalName else ANVILTYPE_MATCH_MAP,
                line_index = i
            )
            if selections_tmp is None:
                for (errorCode, location) in error.items():
                    #来自加载突变文本方法（From `parse_mutation` method）
                    if errorCode == "MISSING_MUTATION_TIME":
                        print("突变时机缺失。\nMutation time is missing.")
                    elif errorCode == "MUTATION_NOT_MATCHED":
                        print("未识别到突变文本。请检查语法。\nMutation text not identified. Please check the syntax.")
                    #来自加载选项方法（From `parse_option` method）
                    elif errorCode == "NOTGIVEN_OPTION_TIER":
                        print("选项位阶和变体位阶同时为空。\nBoth option tier and variant tier are None.")
                    elif errorCode == "INVALID_TIER":
                        print("选项位阶不正确。\nIncorrect option tier.")
                    elif errorCode == "INVALID_NAME":
                        print("选项名称不存在。\nOption name not found.")
                    elif errorCode == "INVALID_VALUE_EXPRESSION":
                        print("取值表达式错误。\nInvalid value expression.")
                    elif errorCode == "OPTION_NOT_MATCHED":
                        print("未识别到选项。请检查语法。\nOption not identified. Please check the syntax.")
                    #来自加载选项树方法（From `parse_option_tree` method）
                    elif errorCode == "INVALID_TIER_TREE":
                        print("选项位阶和变体位阶同时为空。\nBoth option tier and variant tier are None.")
                    elif errorCode == "PROGRAM_DESIGN_FLAW":
                        print("程序设计有误。请联系开发人员修复程序。\nProgram design has a mistake. Please contact the developer to fix the program.")
                    #来自加载选择行为方法（From `parse_selection` method）
                    elif errorCode == "AMBIGUOUS_REROLL_ORDER":
                        print("选项重随数量错误。应重随1个选项。\nIncorrect number of rerolled options. Expected 1 option rerolled.")
                    elif errorCode == "INCORRECT_PICK_COUNT":
                        print("选项选择数量错误。应选择1个选项。\nIncorrect number of selected options. Expected 1 option selected.")
                    elif errorCode == "NOTGIVEN_SELECTION_TIER":
                        print("选择界面位阶和选项位阶同时为空。\nBoth selection screen tier and option tier are None.")
                    elif errorCode == "INVALID_SELECTION_TIER":
                        print("选择界面位阶不正确。\nIncorrect selection screen tier.")
                    elif errorCode == "INVALID_SELECTION_SOURCE":
                        print("选择界面来源不正确。\nIncorrect selection screen source.")
                    elif errorCode == "SOURCE_NOT_MATCHED":
                        print("未识别到选择界面来源。请检查语法和输入语言。\nSelection screen source not identified. Please check the syntax and the input language.")
                    elif errorCode == "OPTION_TEXT_NOT_MATCHED":
                        print("未识别到选项文本。请检查语法和输入语言。\nOption text not identified. Please check the syntax and the input language.")
                    elif errorCode == "SELECTION_NOT_MATCHED":
                        print("未识别到选择界面。请检查语法。\nSelection screen not identified. Please check the syntax.")
                    #残差（Residual）
                    else:
                        print("未知错误。\nUnknown error.")
                    print("位置（Location）：" + "/".join(list(map(str, location))))
            else:
                selections.extend(selections_tmp)
        #导入数据（Save data）
        self.extend(selections, elementId_map = None)
    
    def export_timeline(self, useInternalName: bool = False, useIntegerTier: bool = False, locale: Locale = "zh_CN") -> str:
        #准备一些对应关系，用于还原时间轴文本（Prepare some mappings to restore the timeline text）
        if useInternalName:
            source_map: dict[str, str] = {key: key for key in self.ANVILSOURCE_STRINGTABLE}
            tier_map: dict[str, str | int] = {value: key for key, value in self.TIER_MAP.items()} if useIntegerTier else {key: key for key in self.VALID_TIERS_STR}
            elementName_id_map: dict[str, str] = {key: key for key in self.ANVILTYPE_STRINGTABLE}
        else:
            source_map = {key: value[locale] for key, value in self.ANVILSOURCE_STRINGTABLE.items()}
            tier_map = {key: value[locale] for key, value in self.TIER_STRINGTABLE.items()}
            elementName_id_map = {key: value[locale] for key, value in self.ANVILTYPE_STRINGTABLE.items()}
        #选择动作分组（Selection behavior grouping）
        selection_groups: list[list[Selection]] = [] #每个分组的第一个行为一定是供应行为，最后一个行为一定是选择行为（如有）（In each group, the first action must be a supply action, and the last action must be a select action, if it exists）
        obselete_selection_indices: list[int] = [] #存储无法被划分到任何组的选择行为（Store selection behaviors that can't be categorized into any group）
        selection_index_iter: list[int] = [] #临时存储已经遍历过的选择行为索引（Temporarily store each traversed selection behavior index）
        selection_group_iter: list[Selection] = [] #临时存储每个选择行为分组（Temporarily store each selection behavior group）
        group_open: bool = False #当前分组是否处于开放状态，等待追加选择行为（Whether the current group is open to append any selection behavior）
        for i, selection in enumerate(self.selections):
            if selection["action"] == "supply":
                if group_open:
                    obselete_selection_indices.extend(selection_index_iter)
                    selection_index_iter.clear()
                    selection_group_iter.clear()
                else:
                    group_open = True
                    selection_index_iter.append(i)
                    selection_group_iter.append(selection)
            elif selection["action"] == "reroll":
                if group_open:
                    selection_index_iter.append(i)
                    selection_group_iter.append(selection)
                else:
                    obselete_selection_indices.append(i)
            else:
                if group_open:
                    selection_index_iter.append(i)
                    selection_group_iter.append(selection)
                    group_open = False
                    selection_groups.append(selection_group_iter[:])
                    selection_index_iter.clear()
                    selection_group_iter.clear()
                else:
                    obselete_selection_indices.append(i)
        else: #如果最后一组的最后一个选择行为不是选择动作，则需要通过此分支添加最后一组（If the last selection behavior of the last group isn't a select action, then use this branch to append the last group）
            if group_open:
                group_open = False
                selection_groups.append(selection_group_iter[:])
                selection_index_iter.clear()
                selection_group_iter.clear()
        if len(obselete_selection_indices) > 0:
            print("警告：以下索引指向的选择动作不规范，将不会导出为时间轴文本：\nWarning: Selection behaviors represented by the following indices are invalid and thus won't be exported to timeline texts:\n" + str(obselete_selection_indices))
        #导出时间轴文本（Export timeline）
        parser: TimelineParser = TimelineParser("statanvil", locale = locale, useInternalName = useInternalName)
        result: str = "" #初始化结果字符串（Initialize the result string）
        for i, selection_group in enumerate(selection_groups): #导出结果时，将供应和选择行为导出为一行，将重随和选择行为导出为一行（When the program is going to export the result, the supply and select actions should be exported into one line, and the reroll and select actions should be exported into one line, too）
            if len(selection_group) > 1 and selection_group[-1]["action"] == "select":
                selection1: Selection = selection_group[-2] #倒数第二个选择行为，可能是供应动作或者重随动作（The second selection behavior to last. Might be a supply action or a reroll action）
                selection2: Selection = selection_group[-1] #最后一个选择行为，是选择动作（The last selection behavior is a select action）
                #将倒数第二个选择行为的重随信息保留到最后一个选择行为中（Save the reroll information in the second selection behavior to last to the last selection behavior）
                if selection1.get("rerolled", False):
                    selection2["rerolled"] = True
                else: #这个else也可以不写（This "else" can be skipped）
                    for j, option in enumerate(selection1["selections"]):
                        if option.get("rerolled", False):
                            selection2["selections"][j]["rerolled"] = True
                selection_group_export: list[Selection] = selection_group[:-2] + [selection2] #经过特殊处理，专门用于导出的选择行为分组。与原分组相比，该分组将最后两个选择行为合并为一个行为（A selection behavior group specially processed for export. Compared with the original group, this group combines the last two selection behaviors of the original group into one selection behavior）
            else: #如果最后一条记录是供应或重随动作，也应单独导出，例如在水晶枢纽爆炸时购买了一个属性锻造器但是没有选择（If the final record is a supply or reroll action, it should also be exported, for example a player buys a stat anvil but never select it even if the Nexus explodes）
                selection_group_export = selection_group
            for j, selection in enumerate(selection_group_export):
                record: str = parser.export_selection(selection, source_map, tier_map, elementName_id_map, index = (i + 1, j + 1))
                result += record + "\n"
        return result
    
    def organize_anvil_data(self, useEffectiveCount: bool = False, index: int = -1) -> dict[str, dict[str, dict[str, Any]]]:
        '''
        将某个属性锻造器快照进一步加工成一个另一个Python字典，以供`export_clip`方法使用。<br>Further process a stat anvil snapshot into another Python dictionary to be used by `export_clip` method.
        
        :param useEffectiveCount: 是否统计实际有效的随机元素数量。默认为假。<br>Whether to count the actually effective random element count. False by default.
        
            相比供应的随机元素，实际有效的随机元素还包括转变后的随机元素。<br>Compared to the supplied random elements, the effective random elements additionally include those after transformation.
            
            如果只想要统计卡面上出现的随机元素数量，则应将此参数设置为假。<br>To only count the number of random elements visible on the card, this parameter should be set to False.
        :type useEffectiveCount: bool
        :param index: 快照下标。取值范围是`[-self.snapshot_count, self.snapshot_count - 1]`内的整数。<br>The index of the snapshot. Should be within `[-self.snapshot_count, self.snapshot_count - 1]` range.
        
            如果未指定，则处理当前状态。<br>If it's not specified, this function will try to organize the current status by default.
        :type index: int
        :return: 用于输出为文本的属性锻造器数据。<br>Stat anvil data to be output as a text.
        
            一级键是位阶。二级键是锻造器类型。三级键值对是锻造器相关字段。<br>Each Level-1 key is a tier. Each Level-2 key is an anvil type. Each Level-3 key-value pair is an anvil field.
        :rtype: dict[str, dict[str, dict[str, Any]]]
        '''
        sequence: list[dict[str, dict[str, dict[str, int | float]]]] = self.sequence_effective if useEffectiveCount else self.sequence_supply
        counter: dict[str, dict[str, dict[str, int | float]]] = sequence[index]
        anvil_block: dict[str, dict[str, dict[str, Any]]] = {
            tier: {
                anvilId: {
                    "desc_zh": "法术穿透碎片" if anvilId == "MRPF" or anvilId == "MRPP" else "碎片增幅碎片" if anvilId == "UpgradeShards" else self.ANVILTYPE_STRINGTABLE[anvilId]["zh_CN"], #这里期望使用游戏内显示的名称，所以对这三类属性锻造器进行特殊处理（Here I expect the name practically used in game is displayed, so special handling is performed for these three types of stat anvils）
                    "desc_en": "Magic Penetration Shard" if anvilId == "MRPF" or anvilId == "MRPP" else "Shardholder Value Shard" if anvilId == "UpgradeShards" else self.ANVILTYPE_STRINGTABLE[anvilId]["en_US"],
                    "supply_count": counter[tier][anvilId]["supplyCount"],
                    "select_count": counter[tier][anvilId]["selectCount"]
                } for anvilId in self.VALID_TYPES[tier]
            } for tier in ["Silver", "Gold", "Prismatic"]
        }
        return anvil_block
    
    def export_clip(self, useEffectiveCount: bool = False, index: int = -1, mode: str = "cherry", highlight_change: bool = True) -> tuple[str, list[str], list[int]]:
        '''
        将属性锻造器时间序列中的各个时刻的计数导出为适用于Premiere Pro中的一个文本框剪辑的快照字符串。这个字符串包含所有属性锻造器类型和数量，并通过空格和制表位进行排版。<br>Export the count at each point in the stat anvil sequence into a snapshot string used in a textbox clip in Premiere Pro, which contains the type and the number of all stat anvil types and is inserted with spaces and tabs to beautify the output.
        
        :param useEffectiveCount: 是否统计实际有效的随机元素数量。默认为假。<br>Whether to count the actually effective random element count. False by default.
        
            相比供应的随机元素，实际有效的随机元素还包括转变后的随机元素。<br>Compared to the supplied random elements, the effective random elements additionally include those after transformation.
            
            如果只想要统计卡面上出现的随机元素数量，则应将此参数设置为假。<br>To only count the number of random elements visible on the card, this parameter should be set to False.
        :type useEffectiveCount: bool
        :param index: 快照下标。取值范围是`[-self.snapshot_count, self.snapshot_count - 1]`内的整数。<br>The index of the snapshot. Should be within `[-self.snapshot_count, self.snapshot_count - 1]` range.
        
            如果未指定，则默认导出最近一次选择。<br>If it's not specified, this function will try to export the latest selection by default.
        :type index: int
        :param mode: 游戏模式。决定要导出的属性锻造器字段。包含以下取值：<br>Game mode, which determines the stat anvil fields to export. It supports the following values:
        
            - cherry: （☆）斗魂竞技场。<br>Arena.
            - kiwi: 海克斯大乱斗。<br>ARAM: Mayhem.
        :type mode: Literal["cherry", "kiwi"]
        :param highlight_change: 是否高亮显示变化。默认为真。<br>Whether to highlight all changed numbers. True by default.
        
            如果置为真，则将每个变化的数字单独设置为一个格式运行单位。否则将整个位阶的文本设置为一个格式运行单位。<br>If it's True, then set each changed number as a format run unit. Otherwise, the text of the whole tier is set as a single format run unit.
        :type highlight_change: bool
        :return: 一个三元组。<br>A three-tuple.
        
            - 属性锻造器数量统计表文本。<br>Stat anvil statistics text.
            - 格式列表。<br>Format list.
            - 每个格式运行单位的长度数组。<br>A run length array, composed of each format run unit.
            
            这个运行长度数组用于Premiere Pro的格式范围。<br>This run length array is used as the ranges of formats in Premiere Pro.
        :rtype: tuple[str, list[int]]
        '''
        #参数预处理（Parameter preprocessing）
        if index < - self.snapshot_count or index >= self.snapshot_count:
            print("下标越界。\nIndex out of bounds.")
            return ("", [], [])
        if mode == "kiwi":
            anvilTypes_silver: set[str] = {"AH", "AD", "AP", "Hybrid2", "AM", "MR", "Hybrid3", "HP", "AS", "Hybrid1", "CSC", "LTH", "MRPF"}
            anvilTypes_gold: set[str] = {"AH", "AD", "AP", "Hybrid2", "AM", "MR", "Hybrid3", "HP", "AS", "Hybrid1", "CSC", "LTH", "MRPF"}
            anvilTypes_prismatic: set[str] = {"MS", "HPSZ", "OMV", "TNC", "HSP", "AMP", "MRPP"}
        else:
            anvilTypes_silver = set(self.VALID_SILVER_TYPES)
            anvilTypes_gold = set(self.VALID_GOLD_TYPES)
            anvilTypes_prismatic = set(self.VALID_PRISMATIC_TYPES)
        anvilTypes: dict[str, set[str]] = {"Silver": anvilTypes_silver, "Gold": anvilTypes_gold, "Prismatic": anvilTypes_prismatic} #和`export_counter`方法不同，该方法中`anvilTypes`仅用于执行条件判断，没有顺序的要求，所以用集合加快检索速度（Different `export_counter` method, here `anvilTypes` is only used for condition judgment and doesn't require order, so set is used to accelerate query speed）
        #准备一些常量（Prepare some constants）
        if self.selection_count == 0 or index == 0: #如果是最初的快照，则没有做出任何选择（If the user chooses to export the initial snapshot, then no selection had been made yet）
            phase: str = "initial" #可初始化为任意值（Can be initialized as any value）
            current_selection_tier: Optional[str] = ""
            anvilTypes_selected: list[tuple[Optional[str], str]] = [("", "")] #第一个元素是选项位阶。第二个元素是属性锻造器类型（The first element is the option tier. The second element is the stat anvil type）
            anvilTypes_supplied: tuple[tuple[Optional[str], str], ...] = (("", ""), ("", ""), ("", ""))
        else:
            selection_index: int = index if index < 0 else index - 1 #时间序列中包含原始快照，因此其长度比选择列表大1（The sequence contains the initial snapshot, so its length is greater than the selection list by 1）
            current_selection: Selection = self.selections[selection_index]
            phase = current_selection["action"]
            current_selection_tier = current_selection.get("tier")
            anvilTypes_selected: list[tuple[Optional[str], str]] = [] #两个随机碎片转变后的属性锻造器也视为被选择（Stat anvils transformed from Two Random Shards are also considered picked）
            for option in current_selection["selections"]:
                if option.get("picked", False):
                    anvilTypes_selected.append((current_selection_tier or option.get("tier"), option["id"]))
                    for leaf_path, leaf_option in OptionTreeUtils.leaf_traverse(option):
                        leaf_tier: str = OptionTreeUtils.get_tier(option, leaf_path, current_selection_tier)
                        anvilType_selected: tuple[Optional[str], str] = (leaf_tier, leaf_option["id"])
                        anvilTypes_selected.append(anvilType_selected)
                    break #这要求最多只有一个属性锻造器被选择（This requires at most one stat anvil is selected）
            anvilTypes_supplied = tuple(map(lambda x: (x.get("tier") or current_selection.get("tier"), x["id"]), current_selection["selections"])) #注意：这个列表的长度不一定是3（Note that the length of this list isn't necessarily 3）
        #构建文本（Construct the text and the run length array）
        ##标题和表头（Title and header）
        title_line: str = "<b>              属性锻造器数量统计表"
        header_line: str = "\r位阶\t属性锻造器类别\t数量</b>"
        ##表格主体（Table body）
        anvil_block: dict[str, dict[str, dict[str, Any]]] = self.organize_anvil_data(useEffectiveCount = useEffectiveCount, index = index)
        ###白银阶（Silver）
        silver_block: str = "<normal>" #normal标签为自定义标签，表示不添加任何格式（"normal" tag is a custom tag, which means no format is added）
        silver_append_counter: int = 0
        for (anvilType, anvilData) in anvil_block["Silver"].items():
            if "Silver" in anvilTypes and not anvilType in anvilTypes["Silver"]:
                continue
            #行首（Line header）
            if silver_append_counter == 0:
                silver_header: str = "白银阶" #存储白银阶属性锻造器区块的行首字符串（Store the line header string in the silver stat anvil block）
            elif silver_append_counter == 1:
                supplied_anvil_count: int = self.sequence_tier[index]["Silver"] #已选择的锻造器数量可能少1（The number of selected stat anvils may be one less）
                if supplied_anvil_count == 0:
                    silver_header: str = ""
                else:
                    if current_selection_tier == "Silver" and highlight_change and phase == "supply": #仅在弹出白银阶属性锻造器选择界面时，设置白银阶属性锻造器总数的格式（Only when a silver stat anvil selection screen pops up, set the default format of the total number of silver stat anvils）
                        if supplied_anvil_count == 1:
                            silver_header = "</normal><green>" + f"({supplied_anvil_count})" + "</green><normal>" #<green> = <font color=#00ff00>
                        else:
                            silver_header = "(</normal><green>" + str(supplied_anvil_count) + "</green><normal>)"
                    else:
                        silver_header = f"({supplied_anvil_count})"
            else:
                silver_header = ""
            #锻造器选取比例（Anvil selection ratio）
            if anvilData["select_count"] == 0 and anvilData["supply_count"] == 0: #未出现过的锻造器类型不显示数字（Anvil types that haven't appeared don't display）
                select_ratio_str: str = ""
            else:
                ##已选锻造器数量（Number of selected anvils）
                if ("Silver", anvilType) in anvilTypes_selected and highlight_change and phase == "select":
                    select_count_str: str = "</normal><green>" + str(anvilData["select_count"]) + "</green><normal>"
                else:
                    select_count_str = str(anvilData["select_count"])
                ##提供锻造器数量（Number of supplied anvils）
                if ("Silver", anvilType) in anvilTypes_supplied and highlight_change and phase == "supply":
                    supply_count_str: str = "</normal><green>" + str(anvilData["supply_count"]) + "</green><normal>"
                else:
                    supply_count_str = str(anvilData["supply_count"])
                select_ratio_str = "%s/%s" %(select_count_str, supply_count_str)
            #汇总（Aggregate）
            silver_block += "\r%s\t    %s%s\t%s" %(silver_header, anvilData["desc_zh"], "" if len(anvilData["desc_zh"]) > 4 else "\t", select_ratio_str)
            silver_append_counter += 1
        silver_block += "</normal>"
        ###黄金阶（Gold）
        gold_block: str = "<yellow>" #<yellow> = <font color=#ffff00>
        gold_append_counter: int = 0
        for (anvilType, anvilData) in anvil_block["Gold"].items():
            if "Gold" in anvilTypes and not anvilType in anvilTypes["Gold"]:
                continue
            #行首（Line header）
            if gold_append_counter == 0:
                gold_header: str = "黄金阶" #存储黄金阶属性锻造器区块的行首字符串（Store the line header string in the gold stat anvil block）
            elif gold_append_counter == 1:
                supplied_anvil_count: int = self.sequence_tier[index]["Gold"]
                if supplied_anvil_count == 0:
                    gold_header: str = ""
                else:
                    if current_selection_tier == "Gold" and highlight_change and phase == "supply": #仅在弹出黄金阶属性锻造器选择界面时，设置黄金阶属性锻造器总数的格式（Only when a gold stat anvil selection screen pops up, set the default format of the total number of gold stat anvils）
                        if supplied_anvil_count == 1:
                            gold_header = "</yellow><green>" + f"({supplied_anvil_count})" + "</green><yellow>"
                        else:
                            gold_header = "(</yellow><green>" + str(supplied_anvil_count) + "</green><yellow>)"
                    else:
                        gold_header = f"({supplied_anvil_count})"
            else:
                gold_header = ""
            #锻造器选取比例（Anvil selection ratio）
            if anvilData["select_count"] == 0 and anvilData["supply_count"] == 0:
                select_ratio_str: str = ""
            else:
                #已选锻造器数量（Number of selected anvils）
                if ("Gold", anvilType) in anvilTypes_selected and highlight_change and phase == "select":
                    select_count_str: str = "</yellow><green>" + str(anvilData["select_count"]) + "</green><yellow>"
                else:
                    select_count_str = str(anvilData["select_count"])
                #提供锻造器数量（Number of supplied anvils）
                if ("Gold", anvilType) in anvilTypes_supplied and highlight_change and phase == "supply":
                    supply_count_str: str = "</yellow><green>" + str(anvilData["supply_count"]) + "</green><yellow>"
                else:
                    supply_count_str = str(anvilData["supply_count"])
                select_ratio_str = "%s/%s" %(select_count_str, supply_count_str)
            #汇总（Aggregate）
            gold_block += "\r%s\t    %s%s\t%s" %(gold_header, anvilData["desc_zh"], "" if len(anvilData["desc_zh"]) > 4 else "\t", select_ratio_str)
            gold_append_counter += 1
        gold_block += "</gold>"
        ###棱彩阶（Prismatic）
        prismatic_block: str = "<purple>" #<purple> = <font color=#ff00ff>
        prismatic_append_counter: int = 0
        for (anvilType, anvilData) in anvil_block["Prismatic"].items():
            if "Prismatic" in anvilTypes and not anvilType in anvilTypes["Prismatic"]:
                continue
            #行首（Line header）
            if prismatic_append_counter == 0:
                prismatic_header: str = "棱彩阶" #存储棱彩阶属性锻造器区块的行首字符串（Store the line header string in the prismatic stat anvil block）
            elif prismatic_append_counter == 1:
                supplied_anvil_count: int = self.sequence_tier[index]["Prismatic"]
                if supplied_anvil_count == 0:
                    prismatic_header: str = ""
                else:
                    if current_selection_tier == "Prismatic" and highlight_change and phase == "supply": #仅在弹出棱彩阶属性锻造器选择界面时，设置棱彩阶属性锻造器总数的格式（Only when a prismatic stat anvil selection screen pops up, set the default format of the total number of prismatic stat anvils）
                        if supplied_anvil_count == 1:
                            prismatic_header = "</purple><green>" + f"({supplied_anvil_count})" + "</green><purple>"
                        else:
                            prismatic_header = "(</purple><green>" + str(supplied_anvil_count) + "</green><purple>)"
                    else:
                        prismatic_header = f"({supplied_anvil_count})"
            else:
                prismatic_header = ""
            #锻造器选取比例（Anvil selection ratio）
            if anvilData["select_count"] == 0 and anvilData["supply_count"] == 0:
                select_ratio_str: str = ""
            else:
                #已选锻造器数量（Number of selected anvils）
                if ("Prismatic", anvilType) in anvilTypes_selected and highlight_change and phase == "select":
                    select_count_str: str = "</purple><green>" + str(anvilData["select_count"]) + "</green><purple>"
                else:
                    select_count_str = str(anvilData["select_count"])
                #提供锻造器数量（Number of supplied anvils）
                if ("Prismatic", anvilType) in anvilTypes_supplied and highlight_change and phase == "supply":
                    supply_count_str: str = "</purple><green>" + str(anvilData["supply_count"]) + "</green><purple>"
                else:
                    supply_count_str = str(anvilData["supply_count"])
                select_ratio_str = "%s/%s" %(select_count_str, supply_count_str)
            #汇总（Aggregate）
            prismatic_block += "\r%s\t    %s%s\t%s" %(prismatic_header, anvilData["desc_zh"], "" if len(anvilData["desc_zh"]) > 4 else "\t", select_ratio_str)
            prismatic_append_counter += 1
        prismatic_block += "</purple>"
        anvilTable: str = title_line + header_line + silver_block + gold_block + prismatic_block
        # anvilTable = anvilTable.replace("\n", "\r") #将换行符转换成回车符，以便正则表达式识别。因为元字符“.”不识别换行符（Replace line feed characters by carriage returns for the sake of regex identification, for the metacharacter "." doesn't identify the line feed character）
        #构建运行长度数组（Build the run length array）
        CSS_tag: str = r"[\s\w=#\'\"@\-\.]*"
        sFormat_start: str = f"<(?P<tag>{CSS_tag})>"
        sFormat_end: str = f"</{CSS_tag}>"
        sFormatText: str = sFormat_start + "(?P<text>.*?)" + sFormat_end #贪婪模式求最小匹配（Use greedy mode to get the smallest match）
        pFormatText: re.Pattern[str] = re.compile(sFormatText)
        formatArray: list[str] = [matchObj.group("tag") for matchObj in pFormatText.finditer(anvilTable)]
        style_runLengthArray: list[int] = [len(matchObj.group("text")) for matchObj in pFormatText.finditer(anvilTable)]
        #最后移除所有CSS标签（Finally, remove all CSS tags）
        # sFormat: str = r"<(?P<conclude>/?)(?P<tag>[\s\w=#\'\"@\-\.]*)>" #“conclude”标记是不是一段格式的收尾。“tag”标记格式名称（"conclude" marks whether this is the end of a style. "tag" marks the style name）
        sFormat: str = r"</?[\s\w=#\'\"@\-\.]*>"
        pFormat: re.Pattern[str] = re.compile(sFormat)
        anvilTable = pFormat.sub("", anvilTable)
        return (anvilTable, formatArray, style_runLengthArray)
    
    def copy_counter_PR(self, useEffectiveCount: bool = False, begIndex: int = 0, mode: str = "cherry", res: str = "1920x1080") -> None:
        #参数预处理（Parameter preprocessing）
        if res != "2560x1440":
            res = "1920x1080"
        #定义配置层（Define the config layer）
        config: dict[str, dict[str, Any]] = {
            "1920x1080": {
                "FontSize": 24.0,
                "Leading": 28.8,
                "TabWidth": 96.0,
                "formatCode": {
                    "normal": "QAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAWP///1z///9g////ZP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAYAAAAFAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAQAAAAEAAAAAAAgEAAAJBB9P////j////8////BAAEAAQAAAA=",
                    "b": "RAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADgAAAAAAAAAVP///1j///9c////YP///wEAAAAEAAAAEwAAAE1pY3Jvc29mdFlhSGVpLUJvbGQAAQAAAAwAAAAIAAwABAAIAAgAAAAIAAAAQAAAAAEAAABhADYAGAAAABQAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMAAAACAAEADYAAAACAAAAEAAAABAAAAAAAIBAAACQQfT////4/////P///wQABAAEAAAA",
                    "green": "WAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAXP///2D///9k////aP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAcAAAAGAAUAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAUAAAAGAAAAAAAgEAoAAAAAACQQfz///8EAAQABAAAAAQABgAEAAAAAAAKAAgABgAAAAcACgAAAAAAAAA=",
                    "yellow": "WAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAXP///2D///9k////aP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAcAAAAGAAUAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAUAAAAGAAAAAAAgEAoAAAAAACQQfz///8EAAQABAAAAAQABgAEAAAAAAAKAAgAAAAAAAcACgAAAAAAAAA=",
                    "purple": "UAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAWP///1z///9g////ZP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAcAAAAGAAUAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAUAAAAFAAAAAAAgEAgAAAAAACQQfj////8////BAAEAAQAAAAIAAgAAAAHAAgAAAAAAAAA"
                }
            },
            "2560x1440": {
                "FontSize": 18.0,
                "Leading": 21.6,
                "TabWidth": 128.0,
                "formatCode": {
                    "normal": "QAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAWP///1z///9g////ZP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAYAAAAFAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAQAAAAEAAAAAAAgEAAAMBB9P////j////8////BAAEAAQAAAA=",
                    "b": "RAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADgAAAAAAAAAVP///1j///9c////YP///wEAAAAEAAAAEwAAAE1pY3Jvc29mdFlhSGVpLUJvbGQAAQAAAAwAAAAIAAwABAAIAAgAAAAIAAAAQAAAAAEAAABhADYAGAAAABQAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMAAAACAAEADYAAAACAAAAEAAAABAAAAAAAIBAAADAQfT////4/////P///wQABAAEAAAA",
                    "green": "WAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAXP///2D///9k////aP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAcAAAAGAAUAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAUAAAAGAAAAAAAgEAoAAAAAADAQfz///8EAAQABAAAAAQABgAEAAAAAAAKAAgABgAAAAcACgAAAAAAAAA=",
                    "yellow": "WAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAXP///2D///9k////aP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAcAAAAGAAUAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAUAAAAGAAAAAAAgEAoAAAAAADAQfz///8EAAQABAAAAAQABgAEAAAAAAAKAAgAAAAAAAcACgAAAAAAAAA=",
                    "purple": "UAEAAAAAAABEMyIRDAAAAAAABgAKAAQABgAAAGQAAAAAAF4AHAAUABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAgAAAAAABsABwBeAAAAAAAAARQAAAAAAAABHAAAADQAAAAAAAAAWP///1z///9g////ZP///wEAAAAEAAAADgAAAE1pY3Jvc29mdFlhSGVpAAABAAAADAAAAAgADAAEAAgACAAAAAgAAABAAAAAAQAAAGEANgAcAAAAGAAUAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAIAAQANgAAAAIAAAAUAAAAFAAAAAAAgEAgAAAAAADAQfj////8////BAAEAAQAAAAIAAgAAAAHAAgAAAAAAAAA"
                }
            }
        }
        print("本方法将遍历所有的序列节点，将其文本信息依次导出为适用于Adobe Premiere Pro软件的剪贴板。\nThis method will traverse all nodes in the sequence one by one and export the text into a clipboard window that can be pasted into Adobe Premiere Pro.\n\n在准备就绪后，按下回车键以复制初始状态的文本。\nWhen you're ready, press Enter to copy the text of the initial snapshot.")
        quit: bool = False #标记是否提前退出循环（Marks whether to exit the loop in advance）
        for i in range(begIndex, self.snapshot_count): #遍历序列节点（Traverse sequence nodes）
            phase: str = "initial" if i == 0 else self.selections[i - 1]["action"] #在提示语中显式标记初始状态（Explicitly mark the initial status in the prompt）
            #获取文本和格式信息（Get text and encoding）
            anvilTable, formatArray, styleSheet_runLengthArray = self.export_clip(useEffectiveCount = useEffectiveCount, index = i, mode = mode)
            nFormats: int = len(formatArray)
            #分块复制（Block-wise copy）
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            ##数据对象（DataObject）
            bDataObject: bytes = b"\x00\x00\x00\x00\x00\x00\x00\x00"
            win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["DataObject"], bDataObject)
            ##原始文本（CF_UNICODETEXT）
            win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["CF_UNICODETEXT"], anvilTable)
            ##PS文本格式（Photoshop Text）
            ###编码文本（Encoded text）
            editor_text: bytes = ClipboardUtils.unicode2PSText(anvilTable)
            ###段落表单（Paragraph sheet）
            paragraph_count: int = anvilTable.count("\r") + 1
            paragraphSheet_default: dict[str, dict[str, Any]] = {
                "ParagraphSheet": {
                    "DefaultStyleSheet": 0,
                    "Properties": {
                        "Justification": 0
                    }
                },
                "Adjustments": {
                    "Axis": [1.0, 0.0, 1.0],
                    "XY": [0.0, 0.0]
                }
            }
            paragraphSheet_runArray: list[dict[str, dict[str, Any]]] = [copy.deepcopy(paragraphSheet_default) for _ in range(paragraph_count)] #36段（36 paragraphs）
            paragraphSheet_runLengthArray: list[int] = list(map(len, anvilTable.splitlines(keepends = True))) #段数和上面一致（The number of paragraphs is coincident with above）
            ###样式表单（Style sheet）
            styleSheet_default: dict[str, dict[str, Any]] = {
                "StyleSheet": {
                    "StyleSheetData": {
                        "Font": 0,
                        "FontSize": config[res]["FontSize"],
                        "FauxBold": False,
                        "FauxItalic": False,
                        "AutoLeading": False,
                        "Leading": config[res]["Leading"],
                        "Tracking": 0,
                        "AutoKerning": True,
                        "Kerning": 0,
                        "BaselineShift": 0.0,
                        "FontCaps": 0,
                        "FontBaseline": 0,
                        "Underline": False,
                        "Ligatures": True,
                        "Tsume": 0.0,
                        "FillColor": {
                            "Type": 1,
                            "Values": [1.0, 1.0, 1.0, 1.0]
                        },
                        "StrokeColor": {
                            "Type": 1,
                            "Values": [1.0, 1.0, 1.0, 1.0]
                        },
                        "FillFlag": True,
                        "StrokeFlag": False,
                        "FillFirst": False,
                        "YUnderline": 1,
                        "OutlineWidth": 4.0,
                        "HindiNumbers": False
                    }
                }
            }
            styleSheet_runArray: list[dict[str, dict[str, Any]]] = [copy.deepcopy(styleSheet_default) for _ in range(nFormats)]
            for j in range(nFormats):
                textFormat: str = formatArray[j]
                if textFormat == "normal":
                    pass
                elif textFormat == "b":
                    styleSheet_runArray[j]["StyleSheet"]["StyleSheetData"]["Font"] = 1 #微软雅黑粗体（MicrosoftYaHei bold）
                elif textFormat == "yellow":
                    styleSheet_runArray[j]["StyleSheet"]["StyleSheetData"]["FillColor"]["Values"] = [1.0, 1.0, 1.0, 0.0] #黄色（Yellow）
                elif textFormat == "purple":
                    styleSheet_runArray[j]["StyleSheet"]["StyleSheetData"]["FillColor"]["Values"] = [1.0, 1.0, 0.0, 1.0] #紫色（Purple）
                elif textFormat == "green":
                    styleSheet_runArray[j]["StyleSheet"]["StyleSheetData"]["FillColor"]["Values"] = [1.0, 0.0, 1.0, 0.0] #绿色（Green）
            ###日文换行规则（Kinsoku）
            kinsokuSet: list[dict[str, str]] = [
                {
                    "Name": "PhotoshopKinsokuHard",
                    "NoStart": "、。，．・：；？！ー―’”）〕］｝〉》」』】ヽヾゝゞ々ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ゛゜?!)]},.:;℃℉¢％‰",
                    "NoEnd": "‘“（〔［｛〈《「『【([{￥＄£＠§〒＃",
                    "Keep": "―‥",
                    "Hanging": "、。.,"
                },
                {
                    "Name": "PhotoshopKinsokuSoft",
                    "NoStart": "、。，．・：；？！’”）〕］｝〉》」』】ヽヾゝゞ々",
                    "NoEnd": "‘“（〔［｛〈《「『【",
                    "Keep": "―‥",
                    "Hanging": "、。.,"
                }
            ]
            kinsokuSet_encoded: list[dict[str, bytes]] = [{key: ClipboardUtils.unicode2PSText(value) for (key, value) in elem.items()} for elem in kinsokuSet]
            ###日文字符间距规则（Mojikumi set）
            mojiKumiSet: list[dict[str, str]] = [
                {
                    "InternalName": "Photoshop6MojiKumiSet1"
                },
                {
                    "InternalName": "Photoshop6MojiKumiSet2"
                },
                {
                    "InternalName": "Photoshop6MojiKumiSet3"
                },
                {
                    "InternalName": "Photoshop6MojiKumiSet4"
                }
            ]
            mojiKumiSet_encoded: list[dict[str, bytes]] = [{key: ClipboardUtils.unicode2PSText(value) for (key, value) in elem.items()} for elem in mojiKumiSet]
            ###段落表单集合（Paragraph sheet set）
            paragraphSheetSet_element_default: dict[str, Any] = {
                "Name": ClipboardUtils.unicode2PSText("Normal"),
                "DefaultStyleSheet": 0,
                "Properties": {
                    "Justification": 0,
                    "FirstLineIndent": 0.0,
                    "StartIndent": 0.0,
                    "EndIndent": 0.0,
                    "SpaceBefore": 0.0,
                    "SpaceAfter": 0.0,
                    "AutoHyphenate": True,
                    "HyphenatedWordSize": 6,
                    "PreHyphen": 2,
                    "PostHyphen": 2,
                    "ConsecutiveHyphens": 8,
                    "Zone": 36.0,
                    "WordSpacing": [0.8, 1.0, 1.33],
                    "LetterSpacing": [0.0, 0.0, 0.0],
                    "GlyphSpacing": [1.0, 1.0, 1.0],
                    "AutoLeading": 1.2,
                    "LeadingType": 0,
                    "Hanging": False,
                    "Burasagari": False,
                    "KinsokuOrder": 0,
                    "EveryLineComposer": False
                }
            }
            paragraphSheetSet: list[dict[str, Any]] = [paragraphSheetSet_element_default]
            ###样式表单集合（Style sheet set）
            styleSheetSet_element_default: dict[str, Any] = {
                "Name": ClipboardUtils.unicode2PSText("Normal"),
                "StyleSheetData": {
                    "Font": 2,
                    "FontSize": 12.0,
                    "FauxBold": False,
                    "FauxItalic": False,
                    "AutoLeading": True,
                    "Leading": 27.0,
                    "HorizontalScale": 1.0,
                    "VerticalScale": 1.0,
                    "Tracking": 0,
                    "AutoKerning": True,
                    "Kerning": 0,
                    "BaselineShift": 0.0,
                    "FontCaps": 0,
                    "FontBaseline": 0,
                    "Underline": False,
                    "Strikethrough": False,
                    "Ligatures": True,
                    "DLigatures": False,
                    "BaselineDirection": 2,
                    "Tsume": 0.0,
                    "StyleRunAlignment": 2,
                    "Language": 0,
                    "NoBreak": False,
                    "FillColor": {
                        "Type": 1,
                        "Values": [1.0, 0.0, 0.0, 0.0]
                    },
                    "StrokeColor": {
                        "Type": 1,
                        "Values": [1.0, 0.0, 0.0, 0.0]
                    },
                    "FillFlag": True,
                    "StrokeFlag": False,
                    "FillFirst": True,
                    "YUnderline": 1,
                    "OutlineWidth": 1.0,
                    "CharacterDirection": 0,
                    "HindiNumbers": False,
                    "Kashida": 1,
                    "DiacriticPos": 2
                }
            }
            styleSheetSet: list[dict[str, Any]] = [styleSheetSet_element_default]
            ###字体集（Font set）
            fontSet: list[dict[str, Any]] = [
                {
                    "Name": "MicrosoftYaHei",
                    "Script": 3,
                    "FontType": 1,
                    "Synthetic": 0
                },
                {
                    "Name": "MicrosoftYaHei-Bold",
                    "Script": 3,
                    "FontType": 1,
                    "Synthetic": 0
                },
                {
                    "Name": "Myriad-Roman",
                    "Script": 0,
                    "FontType": 0,
                    "Synthetic": 0
                },
                {
                    "Name": "AdobeInvisFont",
                    "Script": 0,
                    "FontType": 0,
                    "Synthetic": 0
                }
            ]
            fontSet_encoded: list[dict[str, Any]] = [{key: ClipboardUtils.unicode2PSText(value) if key == "Name" else value for (key, value) in elem.items()} for elem in fontSet]
            ###资源字典（Resource dictionary）
            resourceDict: dict[str, Any] = {
                "KinsokuSet": kinsokuSet_encoded,
                "MojiKumiSet": mojiKumiSet_encoded,
                "TheNormalStyleSheet": 0,
                "TheNormalParagraphSheet": 0,
                "ParagraphSheetSet": paragraphSheetSet,
                "StyleSheetSet": styleSheetSet,
                "FontSet": fontSet_encoded,
                "SuperscriptSize": 0.583,
                "SuperscriptPosition": 0.333,
                "SubscriptSize": 0.583,
                "SubscriptPosition": 0.333,
                "SmallCapSize": 0.7
            }
            ###汇总赋值（Consolidated assignment）
            photoshopText_data: dict[str, Any] = {
                "ParagraphTextEditor": {
                    "Editor": {
                        "Text": editor_text
                    },
                    "ParagraphRun": {
                        "DefaultRunData": {
                            "ParagraphSheet": {
                                "DefaultStyleSheet": 0,
                                "Properties": {}
                            },
                            "Adjustments": {
                                "Axis": [1.0, 0.0, 1.0],
                                "XY": [0.0, 0.0]
                            }
                        },
                        "RunArray": paragraphSheet_runArray,
                        "RunLengthArray": paragraphSheet_runLengthArray,
                        "IsJoinable": 1
                    },
                    "StyleRun": {
                        "DefaultRunData": {
                            "StyleSheet": {
                                "StyleSheetData": {}
                            }
                        },
                        "RunArray": styleSheet_runArray,
                        "RunLengthArray": styleSheet_runLengthArray,
                        "IsJoinable": 2
                    },
                    "GridInfo": {
                        "GridIsOn": False,
                        "ShowGrid": False,
                        "GridSize": 18.0,
                        "GridLeading": 22.0,
                        "GridColor": {
                            "Type": 1,
                            "Values": [0.0, 0.0, 0.0, 1.0]
                        },
                        "GridLeadingFillColor": {
                            "Type": 1,
                            "Values": [0.0, 0.0, 0.0, 1.0]
                        },
                        "AlignLineHeightToGridFlags": False
                    },
                    "AntiAlias": 0,
                    "UseFractionalGlyphWidths": False,
                    "Rendered": {
                        "Version": 1,
                        "Shapes": {
                            "WritingDirection": 0,
                            "Children": []
                        }
                    }
                },
                "ResourceDict": resourceDict,
                "DocumentResources": resourceDict
            }
            photoshop_text: bytes = ClipboardUtils.restore_PRClipboard_Photoshop_Text(photoshopText_data)
            win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["Photoshop Text"], photoshop_text)
            ##Adobe文本引擎v2（Adobe Text Engine 2.0）
            ###编码文本（Encoded text）
            editor_text: bytes = ClipboardUtils.unicode2PSText(anvilTable)
            ###字体集（Font set）
            fontSet_engine: list[dict[str, dict[str, Any]]] = [
                {
                    "0": {
                        "99": "CoolTypeFont",
                        "0": {
                            "0": ClipboardUtils.unicode2PSText("MicrosoftYaHei"),
                            "1": 3,
                            "2": 1,
                            "5": ClipboardUtils.unicode2PSText("Version 6.31")
                        }
                    }
                },
                {
                    "0": {
                        "99": "CoolTypeFont",
                        "0": {
                            "0": ClipboardUtils.unicode2PSText("MicrosoftYaHei-Bold"),
                            "1": 3,
                            "2": 1,
                            "5": ClipboardUtils.unicode2PSText("Version 6.31")
                        }
                    }
                },
                {
                    "0": {
                        "99": "CoolTypeFont",
                        "0": {
                            "0": ClipboardUtils.unicode2PSText("Myriad-Roman"),
                            "2": 0
                        }
                    }
                }
            ]
            ###日文换行规则（Kinsoku）
            kinsokuSet_engine: list[dict[str, dict[str, Any]]] = [
                {
                    "0": {
                        "0": ClipboardUtils.unicode2PSText("Hard"),
                        "5": {
                            "0": ClipboardUtils.unicode2PSText("!),.:;?]}¢—’”‰℃℉、。々〉》」』】〕ぁぃぅぇぉっゃゅょゎ゛゜ゝゞァィゥェォッャュョヮヵヶ・ーヽヾ！％），．：；？］｝"),
                            "1": ClipboardUtils.unicode2PSText("([{£§‘“〈《「『【〒〔＃＄（＠［｛￥"),
                            "2": ClipboardUtils.unicode2PSText("—‥…"),
                            "3": ClipboardUtils.unicode2PSText("、。，．"),
                            "4": 1
                        }
                    }
                },
                {
                    "0": {
                        "0": ClipboardUtils.unicode2PSText("Soft"),
                        "5": {
                            "0": ClipboardUtils.unicode2PSText("’”、。々〉》」』】〕ゝゞ・ヽヾ！），．：；？］｝"),
                            "1": ClipboardUtils.unicode2PSText("‘“〈《「『【〔（［｛"),
                            "2": ClipboardUtils.unicode2PSText("—‥…"),
                            "3": ClipboardUtils.unicode2PSText("、。，．"),
                            "4": 2
                        }
                    }
                }
            ]
            ###样式表单集合（Style sheet set）
            styleSheetSet_element_engine_default: dict[str, dict[str, Any]] = {
                "0": {
                    "0": ClipboardUtils.unicode2PSText("Normal"),
                    "6": {
                        "0": 2,
                        "1": 12.0,
                        "2": False,
                        "3": False,
                        "4": True,
                        "5": 27.0,
                        "6": 1.0,
                        "7": 1.0,
                        "8": 0,
                        "9": 0.0,
                        "10": 0.0,
                        "11": 1,
                        "12": 0,
                        "13": 0,
                        "14": 0,
                        "15": 0,
                        "16": 0,
                        "17": 0.0,
                        "18": True,
                        "19": False,
                        "20": False,
                        "21": False,
                        "22": False,
                        "23": False,
                        "24": False,
                        "25": False,
                        "26": False,
                        "27": False,
                        "28": False,
                        "29": False,
                        "30": 0,
                        "31": False,
                        "32": False,
                        "33": False,
                        "34": False,
                        "35": 2,
                        "36": 0.0,
                        "37": 2,
                        "38": 0,
                        "39": 0,
                        "40": False,
                        "41": 2,
                        "42": 0,
                        "43": {
                            "0": 0.5
                        },
                        "44": 2,
                        "45": 2,
                        "46": 7,
                        "47": 0,
                        "48": 0,
                        "49": -1.0,
                        "50": -1.0,
                        "51": 0,
                        "52": False,
                        "53": {
                            "99": "SimplePaint",
                            "0": {
                                "0": 1,
                                "1": [1.0, 0.0, 0.0, 0.0]
                            }
                        },
                        "54": {
                            "99": "SimplePaint",
                            "0": {
                                "0": 1,
                                "1": [1.0, 0.0, 0.0, 0.0]
                            }
                        },
                        "55": {
                            "99": "SimpleBlender"
                        },
                        "56": True,
                        "57": False,
                        "58": True,
                        "59": False,
                        "60": False,
                        "61": 0,
                        "62": 0,
                        "63": 1.0,
                        "64": 4.0,
                        "65": 0.0,
                        "66": [],
                        "67": [],
                        "68": 0,
                        "69": 0,
                        "70": 0,
                        "71": 4,
                        "72": 0.0,
                        "73": 0.0,
                        "74": False,
                        "75": False,
                        "76": False,
                        "77": True,
                        "78": True,
                        "79": {
                            "99": "SimplePaint",
                            "0": {
                                "0": 1,
                                "1": [1.0, 1.0, 1.0, 0.0]
                            }
                        },
                        "80": False,
                        "81": 0,
                        "82": 3.0,
                        "83": 3.0,
                        "84": False,
                        "85": 0,
                        "86": {
                            "99": "SimpleCustomFeature"
                        },
                        "87": 100.0,
                        "88": True,
                        "92": 0.0,
                        "95": {
                            "0": 0.0,
                            "1": 0
                        },
                        "96": True
                    }
                }
            }
            styleSheetSet_engine: list[dict[str, dict[str, Any]]] = [styleSheetSet_element_engine_default]
            ###段落表单集合（Paragraph sheet set）
            paragraphSheetSet_element_engine_default: dict[str, dict[str, Any]] = {
                "0": {
                    "0": ClipboardUtils.unicode2PSText("Normal"),
                    "5": {
                        "0": 0,
                        "1": 0.0,
                        "2": 0.0,
                        "3": 0.0,
                        "4": 0.0,
                        "5": 0.0,
                        "6": 1,
                        "7": 1.2,
                        "8": 0,
                        "9": True,
                        "10": 6,
                        "11": 2,
                        "12": 2,
                        "13": 0,
                        "14": 36.0,
                        "15": True,
                        "16": 0.5,
                        "17": [0.8, 1.0, 1.33],
                        "18": [0.0, 0.0, 0.0],
                        "19": [1.0, 1.0, 1.0],
                        "20": 6,
                        "21": False,
                        "22": 0,
                        "23": False,
                        "24": 0,
                        "25": 0,
                        "27": "nil",
                        "26": False,
                        "28": "nil",
                        "29": False,
                        "30": {},
                        "31": 36.0,
                        "32": {},
                        "33": 0,
                        "34": 7,
                        "35": 1,
                        "36": "nil",
                        "37": 0,
                        "38": False,
                        "39": 0,
                        "40": 2,
                        "41": 0
                    }
                }
            }
            paragraphSheetSet_engine: list[dict[str, dict[str, Any]]] = [paragraphSheetSet_element_engine_default]
            ###段落表单（Paragraph sheet）
            paragraphSheet_engine_default: dict[str, dict[str, Any]] = {
                "0": {
                    "0": ClipboardUtils.unicode2PSText(""),
                    "5": {
                        "0": 0,
                        "31": config[res]["TabWidth"],
                        "33": 0
                    },
                    "6": 0
                }
            }
            paragraphSheet_runArray_engine: list[dict[str, dict[str, Any]]] = [copy.deepcopy(paragraphSheet_engine_default) for _ in range(paragraph_count)]
            paragraphSheet_runLengthArray_engine: list[int] = paragraphSheet_runLengthArray
            ###样式表单（Style sheet）
            # serializedTextProperties: dict[str, str] = {"normal": config[res]["formatCode"]["normal"], "b": config[res]["formatCode"]["b"], "green": config[res]["formatCode"]["green"], "yellow": config[res]["formatCode"]["yellow"], "purple": config[res]["formatCode"]["purple"]} #预定义一些样式的序列化文本属性（Predefine some styles' serialized text properties）
            styleSheet_engine_default: dict[str, dict[str, Any]] = {
                "0": {
                    "0": ClipboardUtils.unicode2PSText(""),
                    "5": 0,
                    "6": {
                        "0": 0,
                        "1": config[res]["FontSize"],
                        "2": False,
                        "3": False,
                        "4": False,
                        "5": config[res]["Leading"],
                        "8": 0,
                        "9": 0.0,
                        "12": 0,
                        "13": 0,
                        "16": 0,
                        "18": True,
                        "36": 0.0,
                        "53": {
                            "99": "SimplePaint",
                            "0": {
                                "0": 1,
                                "1": [1.0, 1.0, 1.0, 1.0]
                            }
                        },
                        "54": {
                            "99": "SimplePaint",
                            "0": {
                                "0": 1,
                                "1": [1.0, 1.0, 1.0, 1.0]
                            }
                        },
                        "56": True,
                        "57": False,
                        "58": False,
                        "63": 4.0,
                        "70": 1,
                        "77": True,
                        "78": False,
                        "86": {
                            "99": "ATEWrapperStyleParamFB",
                            "0": b""
                        },
                        "92": 0.0
                    }
                }
            }
            styleSheet_engine_default["0"]["6"]["86"]["0"] = ClipboardUtils.unicode2PSText(config[res]["formatCode"]["normal"]) #该字符串无法推导得出。用户必须事先在Premiere Pro软件中先套用相关样式，再获取对应的字符串（This string can't be derivated for now. Users must apply the corresponding format in Premiere Pro app and then get this string）
            styleSheet_runArray_engine: list[dict[str, dict[str, Any]]] = [copy.deepcopy(styleSheet_engine_default) for _ in range(nFormats)]
            for j in range(nFormats):
                textFormat: str = formatArray[j]
                if textFormat == "normal":
                    pass
                elif textFormat == "b":
                    styleSheet_runArray_engine[j]["0"]["6"]["0"] = 1 #微软雅黑粗体（MicrosoftYaHei bold）
                    styleSheet_runArray_engine[j]["0"]["6"]["86"]["0"] = ClipboardUtils.unicode2PSText(config[res]["formatCode"]["b"])
                elif textFormat == "yellow":
                    styleSheet_runArray_engine[j]["0"]["6"]["53"]["0"]["1"] = [1.0, 1.0, 1.0, 0.0] #黄色（Yellow）
                    styleSheet_runArray_engine[j]["0"]["6"]["86"]["0"] = ClipboardUtils.unicode2PSText(config[res]["formatCode"]["yellow"])
                elif textFormat == "purple":
                    styleSheet_runArray_engine[j]["0"]["6"]["53"]["0"]["1"] = [1.0, 1.0, 0.0, 1.0] #紫色（Purple）
                    styleSheet_runArray_engine[j]["0"]["6"]["86"]["0"] = ClipboardUtils.unicode2PSText(config[res]["formatCode"]["purple"])
                elif textFormat == "green":
                    styleSheet_runArray_engine[j]["0"]["6"]["53"]["0"]["1"] = [1.0, 0.0, 1.0, 0.0] #绿色（Green）
                    styleSheet_runArray_engine[j]["0"]["6"]["86"]["0"] = ClipboardUtils.unicode2PSText(config[res]["formatCode"]["green"])
            ###汇总赋值（Consolidated assignment）
            adobeTextEngine_data: dict[str, Any] = {
                "98": {
                    "0": 12
                },
                "0": {
                    "1": {
                        "0": fontSet_engine
                    },
                    "4": {
                        "0": kinsokuSet_engine,
                        "1": [
                            {
                                "0": 0
                            },
                            {
                                "0": 1
                            }
                        ]
                    },
                    "5": {
                        "0": styleSheetSet_engine,
                        "1": [
                            {
                                "0": 0
                            }
                        ]
                    },
                    "6": {
                        "0": paragraphSheetSet_engine,
                        "1": [
                            {
                                "0": 0
                            }
                        ]
                    },
                    "8": {}
                },
                "1": {
                    "0": editor_text,
                    "1": {
                        "0": paragraphSheet_runArray_engine,
                        "1": paragraphSheet_runLengthArray_engine
                    },
                    "2": {
                        "0": styleSheet_runArray_engine,
                        "1": styleSheet_runLengthArray
                    },
                    "3": {
                        "0": [
                            {}
                        ],
                        "1": [
                            635
                        ]
                    },
                    "4": {
                        "0": [
                            {}
                        ],
                        "1": [
                            634
                        ]
                    },
                    "6": {
                        "0": [
                            {}
                        ],
                        "1": [
                            634
                        ]
                    }
                }
            }
            adobeTextEngine_text: bytes = ClipboardUtils.restore_PRClipboard_Adobe_Text_Engine_v2(adobeTextEngine_data)
            win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["Adobe Text Engine 2.0"], adobeTextEngine_text)
            ##对象链接与嵌入私有数据（OLE Private Data）
            # bOlePrivateData: bytes = b"\x00\x00\x00\x00\x08\x01\x00\x00\x01\x00\x00\x00\x03\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\r\x00O\x99\xa7\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\xff\xff\xff\xff\x01\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xc3\xc4 \x8f\xa7\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\xff\xff\xff\xff\x01\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xc4\xc4\x8a\xab\xa7\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\xff\xff\xff\xff\x01\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
            # win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["Ole Private Data"], bOlePrivateData)
            ##区域设置（CF_LOCALE）
            win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["CF_LOCALE"], b"\x04\x08\x00\x00")
            ##ANSI文本（CF_TEXT）
            win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["CF_TEXT"], anvilTable.encode("ansi"))
            ##GBK文本（CF_OEMTEXT）
            win32clipboard.SetClipboardData(ClipboardUtils.clipboard_formats["CF_OEMTEXT"], anvilTable.encode("gbk"))
            win32clipboard.CloseClipboard()
            
            #打印快照内容以便比对（Print snapshot content for the sake of comparison）
            print(anvilTable.replace("\r", "\n"))
            
            print("[%d/%d][%s]已复制快照。 | Snapshot copied." %(i + 1, self.snapshot_count, phase))
            print("按回车键以继续，或者输入任意非空字符串以退出。\nPress Enter to continue, or submit any non-empty string to quit.")
            quit: bool = bool(input())
            if quit:
                break
    
    def export_counter(self, useEffectiveCount: bool = False, mode: str = "cherry") -> str:
        #准备表头相关常量（Prepare header related constants）
        if mode == "kiwi":
            anvilTypes_silver: list[str] = ["AH", "AD", "AP", "Hybrid2", "AM", "MR", "Hybrid3", "HP", "AS", "Hybrid1", "CSC", "LTH", "MRPF"]
            anvilTypes_gold: list[str] = ["AH", "AD", "AP", "Hybrid2", "AM", "MR", "Hybrid3", "HP", "AS", "Hybrid1", "CSC", "LTH", "MRPF"]
            anvilTypes_prismatic: list[str] = ["MS", "HPSZ", "OMV", "TNC", "HSP", "AMP", "MRPP"]
        else:
            anvilTypes_silver = self.VALID_SILVER_TYPES
            anvilTypes_gold = self.VALID_GOLD_TYPES
            anvilTypes_prismatic = self.VALID_PRISMATIC_TYPES
        anvilTypes: dict[str, list[str]] = {"Silver": anvilTypes_silver, "Gold": anvilTypes_gold, "Prismatic": anvilTypes_prismatic}
        #确定表头顺序（Determine the order of the headers）
        counters: dict[str, list[Any]] = {"index": [0], "action": ["initial"], "silver_total": [0], "gold_total": [0], "prismatic_total": [0]}
        for tier, anvilTypes_tier in anvilTypes.items():
            for anvilType in anvilTypes_tier:
                key_supply: str = "%s_%s_supplied" %(tier.lower(), anvilType.lower())
                key_select: str = "%s_%s_selected" %(tier.lower(), anvilType.lower())
                counters[key_supply] = [0]
                counters[key_select] = [0]
        #赋值（Assignment）
        for i in range(1, self.snapshot_count):
            selection: Selection = self.selections[i - 1]
            counter2: dict[str, dict[str, dict[str, int | float]]] = self.sequence_effective[i] if useEffectiveCount else self.sequence_supply[i]
            action: str = selection["action"]
            counters["index"].append((i + 1) // 2) #要求选择界面数据必须符合实际顺序，即供应和选择相互交替（Requires the selection data must obey the practical order, namely supply and selection alternate with each other）
            counters["action"].append(action)
            counters["silver_total"].append(sum(map(lambda x: x["selectCount"], counter2["Silver"].values())))
            counters["gold_total"].append(sum(map(lambda x: x["selectCount"], counter2["Gold"].values())))
            counters["prismatic_total"].append(sum(map(lambda x: x["selectCount"], counter2["Prismatic"].values())))
            for tier, anvilTypes_tier in anvilTypes.items():
                for anvilType in anvilTypes_tier:
                    key_supply: str = "%s_%s_supplied" %(tier.lower(), anvilType.lower())
                    key_select: str = "%s_%s_selected" %(tier.lower(), anvilType.lower())
                    counters[key_supply].append(counter2[tier][anvilType]["supplyCount"])
                    counters[key_select].append(counter2[tier][anvilType]["selectCount"])
        #导出表格字符串（Export the tabular string）
        result: str = "\t".join(list(counters.keys())) + "\n" + "\n".join(["\t".join([str(counters[key][i]) for key in counters]) for i in range(self.snapshot_count)])
        return result

#第三部分：主程序（Part 3: Main program）
class SequenceCLI:
    #定义一些用于汇总输出各属性的字符串常量池（Define some stringtables used to summarize and output each attributes）
    ELEMENTTYPE_STRINGTABLE: Stringtable = {
        "": {
            "en_US": "",
            "zh_CN": ""
        },
        "statanvil": {
            "en_US": "Stat anvil",
            "zh_CN": "属性锻造器"
        },
        "augment": {
            "en_US": "Augment",
            "zh_CN": "强化符文"
        }
    }
    LOCALE_STRINGTABLE: Stringtable = {
        "en_US": {
            "en_US": "English (US)",
            "zh_CN": "英语（美国）"
        },
        "zh_CN": {
            "en_US": "Chinese (China)",
            "zh_CN": "中文（中国）"
        }
    }
    
    def __init__(self) -> None:
        '''
        用户交互类的构造函数。<br>Constructor of `SequenceCLI` class.
        
        该类主要用于管理用户输入。<br>This class is mainly designed for managing user input.
        '''
        #初始化一些随机元素序列对象（Initialize some random element sequence objects）
        self.anvilSeq: StatAnvilSequence = StatAnvilSequence() #属性锻造器时间序列对象（A `StatAnvilSequence` object）
        self.sequence: LoLRandomElementSequence = LoLRandomElementSequence() #实际操作的随机元素序列对象（Random element sequence object that the program practically works with）
        #初始化用户操作过程中全局可用的一些配置变量（Initialize some config variables that remain visible during the user's operations）
        self.elementType: str = "" #随机元素类型（Random element type）
        self._elementType_specified: bool = False #标识随机元素类型是否指定过。只影响设置随机元素类型时选项“0”的提示（Marks whether the random element type has been specified. It only influences the prompt of "0" option in `set_elementType` method）
        self.useInternalName_import: bool = False #是否在读取时间轴文本时使用随机元素的内部名称（Whether to use the internal name when reading timeline text）
        self.useInternalName_export: bool = False #是否在导出时间轴文本时使用随机元素的内部名称（Whether to use the internal name when exporting timeline text）
        # self.useIntegerTier_import: bool = False #是否在读取时间轴文本时使用整数位阶。由于词法分析方法已经能够支持处理整数类型的位阶，所以不需要设置这个属性（Whether to use integer tier when reading timeline text. Since the `parse` method of any sub-class of `LoLRandomElementSequence` class can already handle the integer tier, there's no need for this attribute to exist）
        self.useIntegerTier_export: bool = False #是否在导出时间轴文本时使用整数位阶。仅在`useInternalName_export`属性为真时有作用（Whether to use integer tiers when exporting timeline text. Only when `useInternalName_export` attribute is True does this attribute makes a difference）
        self.locale_import: Locale = "zh_CN" #读取时间轴文本时使用的语言（The language used when reading timeline text）
        self.locale_export: Locale = "zh_CN" #导出时间轴文本时使用的语言（The language used when exporting timeline text）
        self.copyOnExport: bool = False #是否在导出时间轴文本或者计数器快照表格的同时将其复制到剪贴板（Whether to copy the timeline text or counter snapshot table to the clipboard while exporting it）
        self.useEffectiveCount: bool = False #是否在统计随机元素的数量时，将卡面转变后的随机元素考虑在内（Whether to count the random elements after transformation when counting the number of random elements）
    
    def summarize_settings(self) -> None:
        '''
        汇总设置相关实例属性并输出。<br>Summarize settings related instance attributes and output them.
        '''
        print("当前操作的随机元素类型：%s。\nCurrently selected random element type: %s."%(self.ELEMENTTYPE_STRINGTABLE[self.elementType]["zh_CN"], self.ELEMENTTYPE_STRINGTABLE[self.elementType]["en_US"]))
        ANVIL_NAME_TYPE_ZH: str = "元素代码" if self.useInternalName_import else "本地化名称"
        ANVIL_NAME_TYPE_EN: str = "element ids" if self.useInternalName_import else "localized names"
        print("程序读取用%s和%s语言撰写的时间轴文本。\nThe program reads timeline text written with %s in %s." %(ANVIL_NAME_TYPE_ZH, self.LOCALE_STRINGTABLE[self.locale_import]["zh_CN"], ANVIL_NAME_TYPE_EN, self.LOCALE_STRINGTABLE[self.locale_import]["en_US"]))
        ANVIL_TIER_COMBO_TYPE_ZH: str = "本地化名称" if not self.useInternalName_export else "元素代码、整数类型的位阶" if self.useIntegerTier_export else "元素代码、字符串类型的位阶"
        ANVIL_TIER_COMBO_TYPE_EN: str = "localized names" if not self.useInternalName_export else "element ids and integer tiers" if self.useIntegerTier_export else "element ids and string tiers"
        print("程序以%s和%s语言输出时间轴文本。\nThe program outputs timeline text written with %s in %s." %(ANVIL_TIER_COMBO_TYPE_ZH, self.LOCALE_STRINGTABLE[self.locale_export]["zh_CN"], ANVIL_TIER_COMBO_TYPE_EN, self.LOCALE_STRINGTABLE[self.locale_export]["en_US"]))
        if self.copyOnExport:
            print("程序将在输出时间轴文本和计数器快照表格的同时将其复制到剪贴板。\nThe program will copy the timeline text and counter snapshot table to clipboard while outputting them.")
        else:
            print("程序在打印时间轴文本和计数器快照表格时不会将其复制到剪贴板。\nThe program will print the timeline text and counter snapshot table but not copy them to the clipboard.")
        if self.useEffectiveCount:
            print("程序在统计随机元素的数量时还会将卡面上的选项转变后的结果考虑在内。\nThe program will count the transformation result of the option on the card when counting the number of random elements.")
        else:
            print("程序在统计随机元素的数量时只会统计卡面上直接出现的选项，而不会对选项转变后的结果进行计数。\nThe program will only count the options that directly appear on the card when counting the number of random elements, and won't count the transformation result of the option on the card.")
    
    def copy_special_characters(self) -> None:
        '''
        将时间轴文本中的特殊字符复制到剪贴板。<br>Copy the special characters in timeline text into clipboard.
        '''
        symbolset: dict[int, dict[str, str]] = {
            1: {"symbol": "↻", "desc_zh": "重随符号", "desc_en": "reroll symbol"},
            2: {"symbol": "√", "desc_zh": "选择符号", "desc_en": "pick symbol"},
            3: {"symbol": "→", "desc_zh": "质变符号", "desc_en": "transmutation symbol"},
            4: {"symbol": "⇒", "desc_zh": "突变符号", "desc_en": "mutation symbol"}
        }
        print("选择您想要复制的符号：\nSelect a symbol to copy:\n0\t返回上一层（Return to the last step）\n" + "\n".join(list(map(lambda x: "%d\t%s\t%s（%s）" %(x, symbolset[x]["symbol"], symbolset[x]["desc_zh"], symbolset[x]["desc_en"]), symbolset))))
        while True:
            option: str = input()
            if option == "":
                continue
            elif option[0] == "0":
                break
            else:
                if option.isdigit() and int(option[0]) in symbolset:
                    pyperclip.copy(symbolset[int(option[0])]["symbol"])
                    print("%s已复制到剪贴板。\n%s has been copied to clipboard." %(symbolset[int(option[0])]["desc_zh"], symbolset[int(option[0])]["desc_en"].capitalize()))
                else:
                    print("您的输入有误！请重新输入。\nERROR input! Please try again.")
    
    def set_elementType(self) -> bool:
        '''
        设置随机元素类型。<br>Set the random element type.
        
        决定要操作的时间序列对象类型。<br>Determine the type of sequence object to manipulate.
        
        :return: 操作是否完成。<br>Whether the operation is finished.
        :rtype: bool
        '''
        finished: bool = False
        print("请选择您想要操作的随机元素类型：\nPlease select a type of the random element you want to work with:\n0\t%s\n☆1\t属性锻造器（Stat anvil）\n!2\t强化符文（Augment）" %("返回上一层（Return to the last step）" if self._elementType_specified else "退出（Exit）"))
        while True:
            elementType_str: str = input()
            if elementType_str == "":
                elementType_str = "1"
            if elementType_str[0] == "0":
                break
            elif elementType_str[0] == "1":
                self.elementType = "statanvil"
                self.sequence = self.anvilSeq
                finished = True
                self._elementType_specified = True
                break
            elif elementType_str[0] == "2":
                print("强化符文时间序列类正在建设中。请等待后续更新。\n`AugmentSequence` class is under construction. Please wait for future updates.")
            else:
                print("您的输入有误！请重新输入。\nERROR input! Please try again.")
        return finished
    
    def set_copyOnExport(self) -> None:
        '''
        设置是否在导出时间轴文本或者计数器快照表格的同时将其复制到剪贴板。<br>Set whether to copy the timeline text or the counter snapshot table to the clipboard while exporting it.
        '''
        if self.copyOnExport:
            print("程序将在导出时间轴文本或者计数器快照表格的同时将其复制到剪贴板。是否更改为仅导出而不复制？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will copy the timeline text or the counter snapshot table to the clipboard while exporting them. Do you want to change it to export without copying? (Submit any non-empty string to change it, or null to cancel the operation.)")
        else:
            print("程序将在导出时间轴文本或者计数器快照表格的同时不将其复制到剪贴板。是否更改为导出且复制？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program won't copy the timeline text or the counter snapshot table to the clipboard while exporting them. Do you want to change it to both export and copy? (Submit any non-empty string to change it, or null to cancel the operation.)")
        confirm: bool = bool(input())
        if confirm:
            self.copyOnExport = not self.copyOnExport
            if self.copyOnExport:
                print("已更改为导出且复制。\nChanged to both export and copy.")
            else:
                print("已更改为仅导出而不复制。\nChanged to export but not copy.")
    
    def set_useInternalName_import(self) -> None:
        '''
        设置导入时间轴文本时，识别本地化名称还是内部代码。<br>Set whether to identify the localized name or internal id when importing timeline text.
        '''
        if self.useInternalName_import:
            print("程序将识别时间轴中的元素代码。是否更改为识别本地化名称？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will identify the element ids in the timeline. Do you want to change it so that the program will identify the localized names instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
        else:
            print("程序将识别时间轴中的本地化名称。是否更改为识别元素代码？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will identify the localized names in the timeline. Do you want to change it so that the program will identify the element ids instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
        confirm: bool = bool(input())
        if confirm:
            self.useInternalName_import = not self.useInternalName_import
            if self.useInternalName_import:
                print("已更改为识别元素代码。\nChanged to identifying element ids.")
            else:
                print("已更改为识别本地化名称。\nChanged to identifying localized names.")
    
    def set_useInternalName_export(self) -> None:
        '''
        设置导出时间轴文本时，输出随机元素的本地化名称还是内部代码。<br>Set whether to output the localized names or internal ids of random elements when exporting timeline text.
        '''
        if self.useInternalName_export:
            print("程序将使用元素代码导出时间轴中的随机元素。是否更改为本地化名称？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will output the random elements as element ids in the timeline. Do you want to change it so that the program will output the localized names instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
        else:
            print("程序将使用本地化名称导出时间轴中的随机元素。是否更改为元素代码？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will output the random elements as localized names in the timeline. Do you want to change it so that the program will output the element ids instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
        confirm: bool = bool(input())
        if confirm:
            self.useInternalName_export = not self.useInternalName_export
            if self.useInternalName_export:
                print("已更改为导出元素代码。\nChanged to exporting element ids.")
            else:
                print("已更改为导出本地化名称。\nChanged to exporting localized names.")
    
    def set_useIntegerTier_export(self) -> None:
        '''
        设置导出时间轴文本时，在导出随机元素的内部代码的前提下，导出位阶的字符串还是整数表示。<br>When the program will export timeline text and internal ids of random elements will be used for export, whether to export the string or integer representation of tiers.
        '''
        if self.useInternalName_export:
            if self.useIntegerTier_export:
                print("程序将以整数形式导出位阶信息。是否更改为以字符串形式导出？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will output tier information in integer form. Do you want to change it so that the program will output it in string form instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
            else:
                print("程序将以字符串形式导出位阶信息。是否更改为以整数形式导出？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will output tier information in string form. Do you want to change it so that the program will output it in integer form instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
            confirm: bool = bool(input())
            if confirm:
                self.useIntegerTier_export = not self.useIntegerTier_export
                if self.useIntegerTier_export:
                    print("已更改为以整数形式导出。\nChanged to exporting in integer form.")
                else:
                    print("已更改为以字符串形式导出。\nChanged to exporting in string form.")
        else:
            print("当前设置项不可用。\nThe current settings option isn't available.")
    
    def set_locale(self, direction: str) -> bool:
        '''
        设置读取时间轴文本的语言。<br>Set the language for timeline text received.
        
        :param direction: 时间轴文本传输方向。<br>Transmiss direction of timeline text.
        
            - in: 读取时间轴文本。<br>Read timeline text.
            - out: 导出时间轴文本。<br>Export timeline text.
        :type direction: Literal["in", "out"]
        :return: 操作是否完成。<br>Whether the operation is finished.
        :rtype: bool
        '''
        finished: bool = False
        DIRECTION_DESC_ZH: str = "读取" if direction == "in" else "导出"
        DIRECTION_DESC_EN: str = "read" if direction == "in" else "export"
        print(f"请选择将要{DIRECTION_DESC_ZH}的时间轴文本的语言：\nPlease select a language for the timeline text to {DIRECTION_DESC_EN}:\n1\t中文（中国）【Chinese (China)】\n2\t英语（美国）【English (US)】")
        while True:
            option: str = input()
            if option == "":
                continue
            elif option[0] == "0":
                break
            elif option[0] == "1":
                if direction == "in":
                    self.locale_import = "zh_CN"
                else:
                    self.locale_export = "zh_CN"
                print(f"程序将{DIRECTION_DESC_ZH}中文（中国）的时间轴文本。\nThe program will {DIRECTION_DESC_EN} timeline text in Chinese (China).")
                finished = True
                break
            elif option[0] == "2":
                if direction == "in":
                    self.locale_import = "en_US"
                else:
                    self.locale_export = "en_US"
                print(f"程序将{DIRECTION_DESC_ZH}英语（美国）的时间轴文本。\nThe program will {DIRECTION_DESC_EN} timeline text in English (US).")
                finished = True
                break
            else:
                print("您的输入有误！请重新输入。\nERROR input! Please try again.")
        return finished
    
    def set_useEffectiveCount(self) -> None:
        '''
        设置在统计随机元素的数量时，是否将卡面转变后的随机元素考虑在内。<br>Set whether to count the random elements after transformation when counting the number of random elements.
        '''
        if self.useEffectiveCount:
            print("程序将在统计随机元素的数量时将卡面上的选项转变后的结果考虑在内。是否更改为只统计卡面上直接出现的选项？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will count the transformation result of the option on the card when counting the number of random elements. Do you want to change it so that the program will only count the options that directly appear on the card instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
        else:
            print("程序将在统计随机元素的数量时只会统计卡面上直接出现的选项，而不会对选项转变后的结果进行计数。是否更改为将卡面上的选项转变后的结果考虑在内？（输入任意非空字符串以更改策略，否则取消操作。）\nThe program will only count the options that directly appear on the card when counting the number of random elements, and won't count the transformation result of the option on the card. Do you want to change it so that the program will count the transformation result of the option on the card instead? (Submit any non-empty string to change it, or null to cancel the operation.)")
        confirm: bool = bool(input())
        if confirm:
            self.useEffectiveCount = not self.useEffectiveCount
            if self.useEffectiveCount:
                print("已更改为将卡面上的选项转变后的结果考虑在内。\nChanged to including transformation result of options on cards.")
            else:
                print("已更改为只统计卡面上直接出现的选项，而不对转变后的结果进行计数。\nChanged to counting only options that directly appear on cards and excluding transformation results.")
    
    def settings_main(self) -> None:
        '''
        修改对象属性的入口。<br>Entrance to changing the object attributes.
        '''
        print("请选择一项设置：\nPlease select an option:\n0\t返回上一层（Return to the last step）\n1\t切换随机元素类型（Switch random element type）\n2\t导出复制策略（Export-copy strategy）\n3\t名称识别策略（Name identification strategy）\n4\t名称导出策略（Name export strategy）\n%s5\t位阶导出策略（Tier export strategy）\n6\t输入语言（Input language）\n7\t输出语言（Output language）\n8\t随机元素数量统计策略（Random element count strategy）" %("" if self.useInternalName_export else "!"))
        while True:
            option: str = input()
            if option == "":
                continue
            elif option[0] == "0":
                break
            elif option[0] == "1":
                self.set_elementType()
            elif option[0] == "2":
                self.set_copyOnExport()
            elif option[0] == "3":
                self.set_useInternalName_import()
            elif option[0] == "4":
                self.set_useInternalName_export()
            elif option[0] == "5":
                self.set_useIntegerTier_export()
            elif option[0] == "6":
                self.set_locale("in")
            elif option[0] == "7":
                self.set_locale("out")
            elif option[0] == "8":
                self.set_useEffectiveCount()
            else:
                print("未找到设置项。请重新输入。\nSettings option not found. Please try again.")
                continue
            print("请选择一项设置：\nPlease select an option:\n0\t返回上一层（Return to the last step）\n1\t切换随机元素类型（Switch random element type）\n2\t导出复制策略（Export-copy strategy）\n3\t名称识别策略（Name identification strategy）\n4\t名称导出策略（Name export strategy）\n%s5\t位阶导出策略（Tier export strategy）\n6\t输入语言（Input language）\n7\t输出语言（Output language）\n8\t随机元素数量统计策略（Random element count strategy）" %("" if self.useInternalName_export else "!"))
    
    def add_selection_linewise(self) -> None:
        '''
        逐行导入选择界面。<br>Import selection screens line by line.
        '''
        print('请逐行输入选择行为的时间轴文本。输入“0”以结束输入。\nPlease input the timeline text of the seletion behaviors line by line. Submit "0" to cancel the input.')
        while True:
            timeline_text: str = input()
            if timeline_text == "":
                continue
            elif timeline_text == "0":
                break
            else:
                selection_count_old: int = self.sequence.selection_count
                self.sequence.parse(timeline_text, useInternalName = self.useInternalName_import, locale = self.locale_import)
                selection_count_new: int = self.sequence.selection_count
                if selection_count_new == selection_count_old:
                    print("导入失败。请检查报错信息。\nImport failed. Please check the error message.")
                else:
                    print("导入成功。\nImport succeeded.")
    
    def add_selection_filewise(self) -> None:
        '''
        从文件读取选择行为序列。<br>Read selection behavior sequence from a file.
        '''
        data_format: str = "" #要导入的数据的格式（Format of the data to import）
        step: int = 1
        while True:
            if step == 0:
                break
            elif step == 1: #设置要读取的数据的格式（Set the format of the data to read）
                print("请选择要导入的选择行为数据文件的格式：\nPlease select a format of the selection behavior data file to read:\n1\t时间轴文本（Timeline text）\n2\tJson")
                while True:
                    data_format_str: str = input()
                    if data_format_str == "":
                        continue
                    elif data_format_str[0] == "0":
                        step -= 2
                        break
                    elif data_format_str[0] == "1":
                        data_format = "timeline"
                        break
                    elif data_format_str[0] == "2":
                        data_format = "json"
                        break
                    else:
                        print("您的输入有误！请重新输入。\nERROR input! Please try again.")
            elif step == 2: #读取文件（Read the file）
                if self.elementType == "statanvil":
                    elementType_desc_zh: str = "属性锻造器"
                    elementType_desc_en: str = "stat anvil"
                else:
                    elementType_desc_zh = "强化符文"
                    elementType_desc_en = "augment"
                if data_format == "timeline":
                    data_format_desc_zh: str = "时间轴"
                    data_format_desc_en: str = "timeline"
                else:
                    data_format_desc_zh = "Json"
                    data_format_desc_en = "json"
                print(f"请输入一个{elementType_desc_zh}选择行为序列{data_format_desc_zh}文件的路径。\nPlease input the path of a {data_format_desc_en} file of {elementType_desc_en} sequence.")
                while True:
                    file_path: str = input()
                    if file_path == "":
                        continue
                    elif file_path == "0":
                        step -= 2
                        break
                    elif not os.path.exists(file_path):
                        print("路径不存在。请重新输入。\nPath not found. Please try again.")
                    elif not os.path.isfile(file_path):
                        print("请输入一个文件的路径。\nPlease input the path of a file.")
                    else:
                        if data_format == "timeline":
                            with open(file_path, "r", encoding = "utf-8") as fp:
                                timeline_text: str = fp.read()
                            selection_count_old = self.sequence.selection_count
                            self.sequence.parse(timeline_text, useInternalName = self.useInternalName_import, locale = self.locale_import)
                            selection_count_new = self.sequence.selection_count
                            selection_count_delta: int = selection_count_new - selection_count_old
                            print("已导入%d条选择行为。\nImported %d selection behavior%s." %(selection_count_delta, selection_count_delta, "s" if selection_count_delta > 1 else ""))
                            break
                        else:
                            try:
                                with open(file_path, "r", encoding = "utf-8") as fp:
                                    records: list[Selection] = json.load(fp)
                            except json.JSONDecodeError:
                                print("选择行为序列文件格式错误。请尝试输入另一个文件。\nSelection behavior sequence format mismatch. Please try another file.")
                            else:
                                selection_count_old = self.sequence.selection_count
                                status: int = self.sequence.extend(records)
                                selection_count_new = self.sequence.selection_count
                                selection_count_delta = selection_count_new - selection_count_old
                                if status == 0:
                                    print("已导入%d条选择行为。\nImported %d selection behavior%s." %(selection_count_delta, selection_count_delta, "s" if selection_count_delta > 1 else ""))
                                    break
                                else:
                                    print("请重新输入。\nPlease try again.")
            elif step == 3:
                break
            else:
                print("步骤异常。请联系开发人员修复程序。\nStep error. Please contact the developer to fix the program.")
                break
            step += 1
    
    def add_selection_main(self) -> None:
        '''
        添加选择行为操作的入口。<br>Entrance to adding selection behaviors.
        '''
        print("请选择添加方式：\nPlease select a method:\n1\t逐行添加（Line by line）\n2\t来自文件（From file）")
        while True:
            method: str = input()
            if method == "":
                continue
            elif method[0] == "0":
                break
            elif method[0] == "1":
                self.add_selection_linewise()
                break
            elif method[0] == "2":
                self.add_selection_filewise()
                break
            else:
                print("您的输入有误！请重新输入。\nERROR input! Please try again.")
    
    def revert_selection(self) -> None:
        '''
        回退选择行为选项的入口。<br>Entrance to reverting selection behavior option.
        '''
        if self.sequence.selection_count == 0:
            print("当前状态已经是初始状态。\nThe current state is already the initial state.")
        else:
            revert_index_min: int = -self.sequence.selection_count
            revert_index_max: int = self.sequence.selection_count - 1
            print('''您想要回退到作出第几次选择“之后”的状态？\nTo which selection point (by index) would you like to revert — specifically, to the state *after* that selection was made?\n1. 输入空字符串以撤销最近一次选择行为。\n   Submit an empty string to redo the latest selection behavior.\n2. 输入%d到%d之间的非零整数来回退到以该整数为索引的选择界面之后的状态。\n   Enter a non-zero integer between %d and %d to return to the state following the selection at that index.\n3. 输入“0”以取消操作。\n   Enter "0" to cancel the operation.)\n警告：该操作是不可逆的！请谨慎选择回退状态。\nWarning: This operation isn't reversible! Please choose the selection to recall with caution.''' %(revert_index_min, revert_index_max, revert_index_min, revert_index_max))
            while True:
                revert_index_str: str = input()
                if revert_index_str == "":
                    self.sequence.recall()
                    print("已撤销最近一次选择。\nLatest selection has been undone.")
                    break
                elif revert_index_str == "0":
                    break
                else:
                    try:
                        revert_index: int = int(revert_index_str)
                    except ValueError:
                        print("请输入一个整数。\nPlease input an integer.")
                    else:
                        if revert_index >= revert_index_min and revert_index <= revert_index_max:
                            self.sequence.restore(-revert_index if revert_index < 0 else revert_index_max - revert_index)
                            print("已撤回到第%d次选择后的状态。\nReverted to the status after selection No. %d." %(self.sequence.selection_count, self.sequence.selection_count))
                            break
                        else:
                            print("请输入%d到%d之间的非零整数。\nPlease input a non-zero integer between %d and %d." %(revert_index_min, revert_index_max, revert_index_min, revert_index_max))
    
    def export_selection_json(self) -> None:
        '''
        将当前正在操作的随机元素序列对象的选择行为数据导出为本地json文件。<br>Export the selection behavior data of the currently active `LoLRandomElementSequence` object to a local json file.
        '''
        print("请输入一个选择行为数据json文件路径。\nPlease input the path of a json file of the selection behavior data.")
        while True:
            file_path: str = input()
            if file_path == "":
                continue
            elif file_path == "0":
                break
            else:
                selections_canonicalized: list[dict[str, Any]] = list(map(LoLRandomElementSequence.canonicalize_selection, self.sequence.selections))
                os.makedirs(os.path.dirname(file_path), exist_ok = True)
                try:
                    with open(file_path, "w", encoding = "utf-8") as fp:
                        json.dump(selections_canonicalized, fp, indent = 4, ensure_ascii = False)
                except PermissionError:
                    print("拒绝访问。\nAccess denied.")
                else:
                    print("导出成功。\nExport succeeded.")
                    break
    
    def copy_counter_PR_cli(self) -> int:
        '''
        将随机元素计数器复制到适用于Adobe Premiere Pro软件的剪贴板中的主函数。<br>The main function that copies random element counters into the clipboard for Adobe Premiere Pro software.
        
        :return: 状态码。<br>Status code.
        
            - 0: 复制完成。<br>Copy finished.
            - 1: 剪贴板格式缺失。<br>Missing clipboard formats.
        :rtype: int
        '''
        #更新系统剪贴板格式（Update system clipboard formats）
        ClipboardUtils.update_clipboard_formats()
        #检查剪贴板格式（Check clipboard formats）
        missing_clipboard_formats: list[str] = [_ for _ in ClipboardUtils.REQUIRED_CLIPBOARD_FORMATS_PR if not _ in ClipboardUtils.clipboard_formats]
        if len(missing_clipboard_formats) > 0:
            print("剪贴板格式不符。请确保您在执行批量复制前已经复制了某个PR文本框中的一段文字。\nClipboard format mismatched. Please make sure you've copied some text in a PR textbox before you perform a bulk copy operation.")
            print("当前系统剪贴板窗口缺失以下格式：\nThe following formats are missing from the current system clipboard window:")
            # print(json.dumps(missing_clipboard_formats, ensure_ascii = False))
            for missing_clipboard_format in missing_clipboard_formats:
                print(f"- {missing_clipboard_format}")
            print("请打开Adobe Premiere Pro软件，在一个序列中创建一个文本框，输入一些文字之后复制该文本框中的文字，再选择此选项。\nPlease open Adobe Premiere Pro software, create a text box in a sequence, input some text into it, then copy the text and finally select this option.\n")
            return 1
        #设置参数（Set parameters）
        step: int = 1 #步骤（Step）
        mode: str = "cherry" #游戏模式。决定呈现哪些随机元素的数量（The mode that random elements belong to, which determines the number of which types of random elements will be displayed）
        begIndex: int = 0 #复制和导出的起始快照的下标（The index of the snapshot to begin to copy and export）
        res: str = "1920x1080" #视频分辨率，决定复制到Premiere Pro的文本框中的文本的字号和制表位排版（Video resolution, which determines the font size and typesetting regarding tabs of the text to be copied into a text box in Premiere Pro）
        while True:
            if step == 0:
                break
            elif step == 1:
                print("第一步：请选择一个游戏模式。\nStep 1: Please select a game mode.\n1\t斗魂竞技场（Arena）\n☆2\t海克斯大乱斗（ARAM: Mayhem）")
                while True:
                    mode_option: str = input()
                    if mode_option == "":
                        mode_option = "2"
                    if mode_option[0] == "0":
                        step -= 2
                        break
                    elif mode_option[0] == "1":
                        mode = "cherry"
                        break
                    elif mode_option[0] == "2":
                        mode = "kiwi"
                        break
                    else:
                        print("您的输入有误！请重新输入。\nERROR input! Please try again.")
            elif step == 2:
                print("第二步：请设置开始复制和导出快照的序号。\nStep 2: Please set the index of the snapshot to start to copy and export.")
                print("取值范围（Range）：[%d, %d]" %(-self.sequence.snapshot_count, self.sequence.snapshot_count - 1))
                print('输入空字符串以从头开始。输入“0”以返回上一步。\nEnter nothing to start from the beginning. Submit "0" to return to the last step.')
                while True:
                    begIndex_str: str = input()
                    if begIndex_str == "":
                        begIndex = 0
                        break
                    elif begIndex_str == "0":
                        step -= 2
                        break
                    else:
                        try:
                            begIndex = int(begIndex_str)
                        except ValueError:
                            print("请输入一个整数。\nPlease input an integer.")
                        else:
                            if begIndex >= -self.sequence.snapshot_count and begIndex < self.sequence.snapshot_count:
                                break
                            else:
                                print("下标越界。请重新输入。\nIndex out of bounds. Please try again.")
            elif step == 3:
                print("第三步：请选择视频分辨率。\nStep 3: Please select a resolution of the video.\n☆1\t1920 × 1080\n2\t2560 × 1440")
                while True:
                    res_option: str = input()
                    if res_option == "":
                        res_option = "1"
                    if res_option[0] == "0":
                        step -= 2
                        break
                    elif res_option[0] == "1":
                        res = "1920x1080"
                        break
                    elif res_option[0] == "2":
                        res = "2560x1440"
                        break
                    else:
                        print("您的输入有误！请重新输入。\nERROR input! Please try again.")
            elif step == 4:
                break
            else:
                print("步骤异常。请联系开发人员修复程序。\nStep error. Please contact the developer to fix the program.")
                break
            step += 1
        #逐时间点复制（Timewise copy）
        if step == 4:
            self.sequence.copy_counter_PR(useEffectiveCount = self.useEffectiveCount, begIndex = begIndex, mode = mode, res = res)
        return 0
    
    def export_counter_table(self) -> str:
        '''
        将计数器序列导出为表格。<br>Export the counter sequence into a table.
        
        :return: 制表位分隔的计数器文本。<br>Tab-delimited counter text.
        :rtype: str
        '''
        mode: str = "" #初始化游戏模式参数（Initialize the game mode parameter）
        ready: bool = False #标记游戏模式参数是否准备就绪（Marks whether the game mode parameter is ready）
        print("请选择一个游戏模式。\nPlease select a game mode.\n1\t斗魂竞技场（Arena）\n☆2\t海克斯大乱斗（ARAM: Mayhem）")
        while True:
            mode_option: str = input()
            if mode_option == "":
                mode_option = "2"
            if mode_option[0] == "0":
                break
            elif mode_option[0] == "1":
                mode = "cherry"
                ready = True
                break
            elif mode_option[0] == "2":
                mode = "kiwi"
                ready = True
                break
            else:
                print("您的输入有误！请重新输入。\nERROR input! Please try again.")
        if ready:
            result: str = self.sequence.export_counter(useEffectiveCount = self.useEffectiveCount, mode = mode)
        else:
            result = ""
        return result
    
    def export_main(self) -> None:
        '''
        导出选项的入口。<br>Entrance to export options.
        '''
        print("请选择一个导出选项：\nPlease select an export option:\n1\t选择行为序列 → 时间轴文本（Selection behavior sequence -> Timeline text）\n2\t选择行为序列 → Json文件（Selection behavior sequence -> Json file）\n3\t计数器快照 → PR剪贴板（Counter snapshot -> PR clipboard）\n4\t计数器序列 → 表格（Counter sequence -> Table）")
        while True:
            option: str = input()
            if option == "":
                continue
            elif option[0] == "0":
                break
            elif option[0] == "1":
                result: str = self.sequence.export_timeline(useInternalName = self.useInternalName_export, useIntegerTier = self.useIntegerTier_export, locale = self.locale_export)
                print(result)
                if self.copyOnExport:
                    pyperclip.copy(result)
                    print("时间轴文本已复制到剪贴板。\nTimeline text has been copied to the clipboard.")
            elif option[0] == "2":
                self.export_selection_json()
            elif option[0] == "3":
                self.copy_counter_PR_cli()
            elif option[0] == "4":
                result: str = self.export_counter_table()
                if result != "":
                    print(result)
                    if self.copyOnExport:
                        pyperclip.copy(result)
                        print("计数器表格已复制到剪贴板。\nCounter table has been copied to the clipboard.")
            else:
                print("您的输入有误！请重新输入。\nERROR input! Please try again.")
                continue
            print("请选择一个导出选项：\nPlease select an export option:\n1\t选择行为序列 → 时间轴文本（Selection behavior sequence -> Timeline text）\n2\t选择行为序列 → Json文件（Selection behavior sequence -> Json file）\n3\t计数器快照 → PR剪贴板（Counter snapshot -> PR clipboard）\n4\t计数器序列 → 表格（Counter sequence -> Table）")
    
    def reset_sequence(self) -> None:
        '''
        清空用户当前正在操作的时间序列，包括清除所有计数器快照和清空选择行为。<br>Clear the sequence that user is currently working with, including clearing all counter snapshots and selection behaviors.
        '''
        if self.sequence.selection_count == 0:
            print("当前状态已经是初始状态。\nThe current state is already the initial state.")
        else:
            print("警告：清空时间序列是不可逆的操作！是否继续？（输入任意非空字符串以确认清空时间序列，否则取消操作。）\nWarning: Clearing the sequence is an irrevisible operation! Do you really want to continue? (Submit any non-empty string to confirm clearing the sequence, or null to cancel the operation.)")
            confirm: bool = bool(input())
            if confirm:
                self.sequence.reset()
                print("已清空所有选择界面以及计数器快照。\nAll selection screens and counter snapshots have been cleared.")
    
    def sequence_main(self) -> None:
        '''
        时间序列操作的主函数。<br>The main function for sequence operations.
        '''
        print("请选择一个操作：\nPlease select an operation:\n-2\t复制特殊符号（Copy special symbols）\n-1\t设置（Settings）\n0\t退出程序（Exit the program）\n1\t添加选择行为（Add selections）\n%s2\t回退选择行为（Revert selections）\n3\t导出选择行为（Export selections）\n%s4\t重置序列（Reset sequence）\n5\t输出当前设置（Output current settings）" %("!" if self.sequence.selection_count == 0 else "", "!" if self.sequence.selection_count == 0 else ""))
        while True:
            operation: str = input()
            if operation == "":
                continue
            elif operation[0] == "0":
                break
            elif operation == "-2":
                self.copy_special_characters()
            elif operation == "-1":
                self.settings_main()
            elif operation[0] == "1":
                self.add_selection_main()
            elif operation[0] == "2":
                self.revert_selection()
            elif operation[0] == "3":
                self.export_main()
            elif operation[0] == "4":
                self.reset_sequence()
            elif operation[0] == "5":
                self.summarize_settings()
            else:
                print("您的输入有误！请重新输入。\nERROR input! Please try again.")
                continue
            print("请选择一个操作：\nPlease select an operation:\n-2\t复制特殊符号（Copy special symbols）\n-1\t设置（Settings）\n0\t退出程序（Exit the program）\n1\t添加选择行为（Add selections）\n%s2\t回退选择行为（Revert selections）\n3\t导出选择行为（Export selections）\n%s4\t重置序列（Reset sequence）\n5\t输出当前设置（Output current settings）" %("!" if self.sequence.selection_count == 0 else "", "!" if self.sequence.selection_count == 0 else ""))

def main() -> None:
    '''
    主函数，作为各个功能的入口。<br>Main function, as the entrance to each function.
    '''
    ui: SequenceCLI = SequenceCLI()
    if ui.set_elementType(): #一定要在程序运行之初将`ui.sequence`初始化为一个子类的对象（`ui.sequence` must be initialized as an object of a sub-class at the very beginning of the program execution）
        ui.summarize_settings() #在程序运行之初，输出所有设置项（At the beginning of the program execution, output all settings）
        ui.sequence_main()

def debug() -> None:
    '''
    调试函数。用于测试。<br>Debug function. For test.
    '''
    #属性锻造器时间序列（Stat anvil sequence）
    anvilSeq: StatAnvilSequence = StatAnvilSequence()
    #时间轴文本读写（Timeline text read and export）
    with open(os.path.expanduser("example/v2/StatAnvilSequence-Malphite-zh_CN.txt"), "r", encoding = "utf-8") as fp:
        timeline_text: str = fp.read()
    # timeline_text: str = "（1）（属性叠属性！）（白银阶）穿甲碎片、攻击速度碎片、生命值碎片（√）\n（2）（属性叠属性！）（棱彩阶）护甲穿透碎片、生命值与体型碎片（√）、全能吸血碎片\n（3）（属性叠属性！）（棱彩阶）韧性碎片、全能吸血碎片（√）、治疗与护盾强度碎片"
    anvilSeq.parse(timeline_text, useInternalName = False, locale = "zh_CN")
    timeline_text_transform: str = anvilSeq.export_timeline(useInternalName = False, useIntegerTier = False, locale = "en_US")
    print(timeline_text_transform)
    counter_table: str = anvilSeq.export_counter(mode = "kiwi")
    anvil_block: dict[str, dict[str, dict[str, Any]]] = anvilSeq.organize_anvil_data()
    print(json.dumps(anvil_block, indent = 4, ensure_ascii = False))
    input("按回车键复制属性锻造器选择序列时间轴文本。\nPress Enter to copy the stat anvil selection sequence timeline text.\n")
    pyperclip.copy(timeline_text_transform)
    input("按回车键复制属性锻造器选择序列数据。\nPress Enter to copy the stat anvil selection sequence data.\n")
    pyperclip.copy(json.dumps(anvilSeq.selections, indent = 4, ensure_ascii = False))
    input("按回车键复制属性锻造器计数表格。\nPress Enter to copy the stat anvil counter table.\n")
    pyperclip.copy(counter_table)

if __name__ == "__main__":
    main()
    # debug()
