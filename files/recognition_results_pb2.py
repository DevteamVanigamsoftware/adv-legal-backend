from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from google.protobuf import reflection as _reflection
from google.protobuf import symbol_database as _symbol_database

# @@protoc_insertion_point(imports)

_sym_db = _symbol_database.Default()

DESCRIPTOR = _descriptor.FileDescriptor(
    name = 'recognition_results.proto',
    package = 'main',
    syntax = 'proto3',
    serialized_options = None,
    serialized_pb = b'\n\x19recognition_results.proto\x12\x04main\"\xce\x02\n\x08\x44ocument\x12\x0f\n\x07version\x18\x01 \x01(\x05\x12#\n\ncharacters\x18\x02 \x03(\x0b\x32\x0f.main.Character\x12\x19\n\x05pages\x18\x03 \x03(\x0b\x32\n.main.Page\x12\x1b\n\x06tables\x18\x04 \x03(\x0b\x32\x0b.main.Table\x12$\n\x0btable_cells\x18\x05 \x03(\x0b\x32\x0f.main.TableCell\x12\x19\n\x05\x66onts\x18\x06 \x03(\x0b\x32\n.main.Font\x12\"\n\nfont_sizes\x18\x07 \x03(\x0b\x32\x0e.main.FontSize\x12$\n\x0b\x66ont_styles\x18\x08 \x03(\x0b\x32\x0f.main.FontStyle\x12\x1d\n\x07headers\x18\t \x03(\x0b\x32\x0c.main.Header\x12\x1d\n\x07\x66ooters\x18\n \x03(\x0b\x32\x0c.main.Footer\x12\x0b\n\x03md5\x18\x12 \x01(\x0c\"T\n\tCharacter\x12\x0f\n\x07unicode\x18\x01 \x01(\r\x12\r\n\x05\x65rror\x18\x02 \x01(\r\x12\'\n\x0c\x62ounding_box\x18\x03 \x01(\x0b\x32\x11.main.BoundingBox\"h\n\x04Page\x12#\n\x05range\x18\x01 \x01(\x0b\x32\x14.main.CharacterRange\x12\r\n\x05width\x18\x02 \x01(\r\x12\x0e\n\x06height\x18\x03 \x01(\r\x12\r\n\x05\x64pi_x\x18\x04 \x01(\r\x12\r\n\x05\x64pi_y\x18\x05 \x01(\r\"(\n\x05Table\x12\n\n\x02id\x18\x01 \x01(\r\x12\x13\n\x0bpage_number\x18\x02 \x01(\r\"\xd5\x01\n\tTableCell\x12\n\n\x02id\x18\x01 \x01(\r\x12\'\n\x0c\x62ounding_box\x18\x02 \x01(\x0b\x32\x11.main.BoundingBox\x12%\n\x10\x62\x61\x63kground_color\x18\x03 \x01(\x0b\x32\x0b.main.Color\x12\x19\n\x11left_border_width\x18\x04 \x01(\r\x12\x1a\n\x12right_border_width\x18\x05 \x01(\r\x12\x18\n\x10top_border_width\x18\x06 \x01(\r\x12\x1b\n\x13\x62ottom_border_width\x18\x07 \x01(\r\"[\n\x04\x46ont\x12#\n\x05range\x18\x01 \x01(\x0b\x32\x14.main.CharacterRange\x12\x0c\n\x04name\x18\x02 \x01(\t\x12\r\n\x05serif\x18\x03 \x01(\x08\x12\x11\n\tmonospace\x18\x04 \x01(\x08\"=\n\x08\x46ontSize\x12#\n\x05range\x18\x01 \x01(\x0b\x32\x14.main.CharacterRange\x12\x0c\n\x04size\x18\x02 \x01(\r\"u\n\tFontStyle\x12#\n\x05range\x18\x01 \x01(\x0b\x32\x14.main.CharacterRange\x12$\n\x05style\x18\x02 \x01(\x0e\x32\x15.main.FontStyle.Style\"\x1d\n\x05Style\x12\x08\n\x04\x42OLD\x10\x00\x12\n\n\x06ITALIC\x10\x01\"(\n\x05\x43olor\x12\t\n\x01r\x18\x01 \x01(\r\x12\t\n\x01g\x18\x02 \x01(\r\x12\t\n\x01\x62\x18\x03 \x01(\r\"=\n\x0b\x42oundingBox\x12\n\n\x02x1\x18\x01 \x01(\r\x12\n\n\x02y1\x18\x02 \x01(\r\x12\n\n\x02x2\x18\x03 \x01(\r\x12\n\n\x02y2\x18\x04 \x01(\r\",\n\x0e\x43haracterRange\x12\r\n\x05start\x18\x01 \x01(\r\x12\x0b\n\x03\x65nd\x18\x02 \x01(\r\"-\n\x06Header\x12#\n\x05range\x18\x01 \x01(\x0b\x32\x14.main.CharacterRange\"-\n\x06\x46ooter\x12#\n\x05range\x18\x01 \x01(\x0b\x32\x14.main.CharacterRangeb\x06proto3'
)

_FONTSTYLE_STYLE = _descriptor.EnumDescriptor(
    name = 'Style',
    full_name = 'main.FontStyle.Style',
    filename = None,
    file = DESCRIPTOR,
    values = [
        _descriptor.EnumValueDescriptor(
            name = 'BOLD', index = 0, number = 0,
            serialized_options = None,
            type = None),
        _descriptor.EnumValueDescriptor(
            name = 'ITALIC', index = 1, number = 1,
            serialized_options = None,
            type = None),
    ],
    containing_type = None,
    serialized_options = None,
    serialized_start = 1066,
    serialized_end = 1095,
)
_sym_db.RegisterEnumDescriptor(_FONTSTYLE_STYLE)

_DOCUMENT = _descriptor.Descriptor(
    name = 'Document',
    full_name = 'main.Document',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'version', full_name = 'main.Document.version', index = 0,
            number = 1, type = 5, cpp_type = 1, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'characters', full_name = 'main.Document.characters', index = 1,
            number = 2, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'pages', full_name = 'main.Document.pages', index = 2,
            number = 3, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'tables', full_name = 'main.Document.tables', index = 3,
            number = 4, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'table_cells', full_name = 'main.Document.table_cells', index = 4,
            number = 5, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'fonts', full_name = 'main.Document.fonts', index = 5,
            number = 6, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'font_sizes', full_name = 'main.Document.font_sizes', index = 6,
            number = 7, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'font_styles', full_name = 'main.Document.font_styles', index = 7,
            number = 8, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'headers', full_name = 'main.Document.headers', index = 8,
            number = 9, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'footers', full_name = 'main.Document.footers', index = 9,
            number = 10, type = 11, cpp_type = 10, label = 3,
            has_default_value = False, default_value = [],
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'md5', full_name = 'main.Document.md5', index = 10,
            number = 18, type = 12, cpp_type = 9, label = 1,
            has_default_value = False, default_value = b"",
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 36,
    serialized_end = 370,
)

_CHARACTER = _descriptor.Descriptor(
    name = 'Character',
    full_name = 'main.Character',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'unicode', full_name = 'main.Character.unicode', index = 0,
            number = 1, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'error', full_name = 'main.Character.error', index = 1,
            number = 2, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'bounding_box', full_name = 'main.Character.bounding_box', index = 2,
            number = 3, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 372,
    serialized_end = 456,
)

_PAGE = _descriptor.Descriptor(
    name = 'Page',
    full_name = 'main.Page',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'range', full_name = 'main.Page.range', index = 0,
            number = 1, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'width', full_name = 'main.Page.width', index = 1,
            number = 2, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'height', full_name = 'main.Page.height', index = 2,
            number = 3, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'dpi_x', full_name = 'main.Page.dpi_x', index = 3,
            number = 4, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'dpi_y', full_name = 'main.Page.dpi_y', index = 4,
            number = 5, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 458,
    serialized_end = 562,
)

_TABLE = _descriptor.Descriptor(
    name = 'Table',
    full_name = 'main.Table',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'id', full_name = 'main.Table.id', index = 0,
            number = 1, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'page_number', full_name = 'main.Table.page_number', index = 1,
            number = 2, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 564,
    serialized_end = 604,
)

_TABLECELL = _descriptor.Descriptor(
    name = 'TableCell',
    full_name = 'main.TableCell',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'id', full_name = 'main.TableCell.id', index = 0,
            number = 1, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'bounding_box', full_name = 'main.TableCell.bounding_box', index = 1,
            number = 2, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'background_color', full_name = 'main.TableCell.background_color', index = 2,
            number = 3, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'left_border_width', full_name = 'main.TableCell.left_border_width', index = 3,
            number = 4, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'right_border_width', full_name = 'main.TableCell.right_border_width', index = 4,
            number = 5, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'top_border_width', full_name = 'main.TableCell.top_border_width', index = 5,
            number = 6, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'bottom_border_width', full_name = 'main.TableCell.bottom_border_width', index = 6,
            number = 7, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 607,
    serialized_end = 820,
)

_FONT = _descriptor.Descriptor(
    name = 'Font',
    full_name = 'main.Font',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'range', full_name = 'main.Font.range', index = 0,
            number = 1, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'name', full_name = 'main.Font.name', index = 1,
            number = 2, type = 9, cpp_type = 9, label = 1,
            has_default_value = False, default_value = b"".decode('utf-8'),
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'serif', full_name = 'main.Font.serif', index = 2,
            number = 3, type = 8, cpp_type = 7, label = 1,
            has_default_value = False, default_value = False,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'monospace', full_name = 'main.Font.monospace', index = 3,
            number = 4, type = 8, cpp_type = 7, label = 1,
            has_default_value = False, default_value = False,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 822,
    serialized_end = 913,
)

_FONTSIZE = _descriptor.Descriptor(
    name = 'FontSize',
    full_name = 'main.FontSize',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'range', full_name = 'main.FontSize.range', index = 0,
            number = 1, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'size', full_name = 'main.FontSize.size', index = 1,
            number = 2, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 915,
    serialized_end = 976,
)

_FONTSTYLE = _descriptor.Descriptor(
    name = 'FontStyle',
    full_name = 'main.FontStyle',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'range', full_name = 'main.FontStyle.range', index = 0,
            number = 1, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'style', full_name = 'main.FontStyle.style', index = 1,
            number = 2, type = 14, cpp_type = 8, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
        _FONTSTYLE_STYLE,
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 978,
    serialized_end = 1095,
)

_COLOR = _descriptor.Descriptor(
    name = 'Color',
    full_name = 'main.Color',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'r', full_name = 'main.Color.r', index = 0,
            number = 1, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'g', full_name = 'main.Color.g', index = 1,
            number = 2, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'b', full_name = 'main.Color.b', index = 2,
            number = 3, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 1097,
    serialized_end = 1137,
)

_BOUNDINGBOX = _descriptor.Descriptor(
    name = 'BoundingBox',
    full_name = 'main.BoundingBox',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'x1', full_name = 'main.BoundingBox.x1', index = 0,
            number = 1, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'y1', full_name = 'main.BoundingBox.y1', index = 1,
            number = 2, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'x2', full_name = 'main.BoundingBox.x2', index = 2,
            number = 3, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'y2', full_name = 'main.BoundingBox.y2', index = 3,
            number = 4, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 1139,
    serialized_end = 1200,
)

_CHARACTERRANGE = _descriptor.Descriptor(
    name = 'CharacterRange',
    full_name = 'main.CharacterRange',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'start', full_name = 'main.CharacterRange.start', index = 0,
            number = 1, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
        _descriptor.FieldDescriptor(
            name = 'end', full_name = 'main.CharacterRange.end', index = 1,
            number = 2, type = 13, cpp_type = 3, label = 1,
            has_default_value = False, default_value = 0,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 1202,
    serialized_end = 1246,
)

_HEADER = _descriptor.Descriptor(
    name = 'Header',
    full_name = 'main.Header',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'range', full_name = 'main.Header.range', index = 0,
            number = 1, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 1248,
    serialized_end = 1293,
)

_FOOTER = _descriptor.Descriptor(
    name = 'Footer',
    full_name = 'main.Footer',
    filename = None,
    file = DESCRIPTOR,
    containing_type = None,
    fields = [
        _descriptor.FieldDescriptor(
            name = 'range', full_name = 'main.Footer.range', index = 0,
            number = 1, type = 11, cpp_type = 10, label = 1,
            has_default_value = False, default_value = None,
            message_type = None, enum_type = None, containing_type = None,
            is_extension = False, extension_scope = None,
            serialized_options = None, file = DESCRIPTOR),
    ],
    extensions = [
    ],
    nested_types = [],
    enum_types = [
    ],
    serialized_options = None,
    is_extendable = False,
    syntax = 'proto3',
    extension_ranges = [],
    oneofs = [
    ],
    serialized_start = 1295,
    serialized_end = 1340,
)

_DOCUMENT.fields_by_name['characters'].message_type = _CHARACTER
_DOCUMENT.fields_by_name['pages'].message_type = _PAGE
_DOCUMENT.fields_by_name['tables'].message_type = _TABLE
_DOCUMENT.fields_by_name['table_cells'].message_type = _TABLECELL
_DOCUMENT.fields_by_name['fonts'].message_type = _FONT
_DOCUMENT.fields_by_name['font_sizes'].message_type = _FONTSIZE
_DOCUMENT.fields_by_name['font_styles'].message_type = _FONTSTYLE
_DOCUMENT.fields_by_name['headers'].message_type = _HEADER
_DOCUMENT.fields_by_name['footers'].message_type = _FOOTER
_CHARACTER.fields_by_name['bounding_box'].message_type = _BOUNDINGBOX
_PAGE.fields_by_name['range'].message_type = _CHARACTERRANGE
_TABLECELL.fields_by_name['bounding_box'].message_type = _BOUNDINGBOX
_TABLECELL.fields_by_name['background_color'].message_type = _COLOR
_FONT.fields_by_name['range'].message_type = _CHARACTERRANGE
_FONTSIZE.fields_by_name['range'].message_type = _CHARACTERRANGE
_FONTSTYLE.fields_by_name['range'].message_type = _CHARACTERRANGE
_FONTSTYLE.fields_by_name['style'].enum_type = _FONTSTYLE_STYLE
_FONTSTYLE_STYLE.containing_type = _FONTSTYLE
_HEADER.fields_by_name['range'].message_type = _CHARACTERRANGE
_FOOTER.fields_by_name['range'].message_type = _CHARACTERRANGE
DESCRIPTOR.message_types_by_name['Document'] = _DOCUMENT
DESCRIPTOR.message_types_by_name['Character'] = _CHARACTER
DESCRIPTOR.message_types_by_name['Page'] = _PAGE
DESCRIPTOR.message_types_by_name['Table'] = _TABLE
DESCRIPTOR.message_types_by_name['TableCell'] = _TABLECELL
DESCRIPTOR.message_types_by_name['Font'] = _FONT
DESCRIPTOR.message_types_by_name['FontSize'] = _FONTSIZE
DESCRIPTOR.message_types_by_name['FontStyle'] = _FONTSTYLE
DESCRIPTOR.message_types_by_name['Color'] = _COLOR
DESCRIPTOR.message_types_by_name['BoundingBox'] = _BOUNDINGBOX
DESCRIPTOR.message_types_by_name['CharacterRange'] = _CHARACTERRANGE
DESCRIPTOR.message_types_by_name['Header'] = _HEADER
DESCRIPTOR.message_types_by_name['Footer'] = _FOOTER
_sym_db.RegisterFileDescriptor(DESCRIPTOR)

Document = _reflection.GeneratedProtocolMessageType('Document', (_message.Message,), {
    'DESCRIPTOR':_DOCUMENT,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Document)
})
_sym_db.RegisterMessage(Document)

Character = _reflection.GeneratedProtocolMessageType('Character', (_message.Message,), {
    'DESCRIPTOR':_CHARACTER,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Character)
})
_sym_db.RegisterMessage(Character)

Page = _reflection.GeneratedProtocolMessageType('Page', (_message.Message,), {
    'DESCRIPTOR':_PAGE,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Page)
})
_sym_db.RegisterMessage(Page)

Table = _reflection.GeneratedProtocolMessageType('Table', (_message.Message,), {
    'DESCRIPTOR':_TABLE,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Table)
})
_sym_db.RegisterMessage(Table)

TableCell = _reflection.GeneratedProtocolMessageType('TableCell', (_message.Message,), {
    'DESCRIPTOR':_TABLECELL,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.TableCell)
})
_sym_db.RegisterMessage(TableCell)

Font = _reflection.GeneratedProtocolMessageType('Font', (_message.Message,), {
    'DESCRIPTOR':_FONT,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Font)
})
_sym_db.RegisterMessage(Font)

FontSize = _reflection.GeneratedProtocolMessageType('FontSize', (_message.Message,), {
    'DESCRIPTOR':_FONTSIZE,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.FontSize)
})
_sym_db.RegisterMessage(FontSize)

FontStyle = _reflection.GeneratedProtocolMessageType('FontStyle', (_message.Message,), {
    'DESCRIPTOR':_FONTSTYLE,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.FontStyle)
})
_sym_db.RegisterMessage(FontStyle)

Color = _reflection.GeneratedProtocolMessageType('Color', (_message.Message,), {
    'DESCRIPTOR':_COLOR,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Color)
})
_sym_db.RegisterMessage(Color)

BoundingBox = _reflection.GeneratedProtocolMessageType('BoundingBox', (_message.Message,), {
    'DESCRIPTOR':_BOUNDINGBOX,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.BoundingBox)
})
_sym_db.RegisterMessage(BoundingBox)

CharacterRange = _reflection.GeneratedProtocolMessageType('CharacterRange', (_message.Message,), {
    'DESCRIPTOR':_CHARACTERRANGE,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.CharacterRange)
})
_sym_db.RegisterMessage(CharacterRange)

Header = _reflection.GeneratedProtocolMessageType('Header', (_message.Message,), {
    'DESCRIPTOR':_HEADER,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Header)
})
_sym_db.RegisterMessage(Header)

Footer = _reflection.GeneratedProtocolMessageType('Footer', (_message.Message,), {
    'DESCRIPTOR':_FOOTER,
    '__module__':'recognition_results_pb2'
    # @@protoc_insertion_point(class_scope:main.Footer)
})
_sym_db.RegisterMessage(Footer)

# @@protoc_insertion_point(module_scope)