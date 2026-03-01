"""Unit tests for BaseSlicerSchema.convert_to_cli_args() serialization."""

from slicer_engine.core import BasePrusaSlicerOptions


class ConcreteOptions(BasePrusaSlicerOptions):
    """Minimal concrete subclass for testing CLI arg serialization."""

    flag_field: bool = False
    int_field: int | None = None
    float_field: float | None = None
    str_field: str | None = None
    bool_field: bool | None = None


class SupportMaterialModel(BasePrusaSlicerOptions):
    """Minimal model for regression testing support_material boolean."""

    support_material: bool = False


class TestBooleanTrue:
    """True should emit --flag-name (no value)."""

    def test_true_emits_flag_only(self) -> None:
        # given
        opts = ConcreteOptions(flag_field=True)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--flag-field"]

    def test_true_no_equals_sign(self) -> None:
        # given
        opts = ConcreteOptions(flag_field=True)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert not any("=" in arg for arg in args)


class TestBooleanFalse:
    """Explicitly set False should emit --flag-name=0 (regression: not 'False')."""

    def test_false_emits_flag_equals_zero(self) -> None:
        # given
        opts = ConcreteOptions(flag_field=False)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--flag-field=0"]

    def test_false_does_not_emit_string_false(self) -> None:
        """Regression: bool False must NOT produce --flag=False."""
        # given
        opts = ConcreteOptions(flag_field=False)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert "False" not in args
        assert "--flag-field=False" not in args

    def test_false_uses_equals_not_space(self) -> None:
        """False must use =0 format, not space-separated 0."""
        # given
        opts = ConcreteOptions(flag_field=False)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert "--flag-field=0" in args
        # Must NOT be space-separated (would be treated as filename by PrusaSlicer)
        assert "0" not in args or args == ["--flag-field=0"]


class TestDefaultFalseNotEmitted:
    """Default False (not explicitly set) should not appear in output."""

    def test_default_false_not_in_args(self) -> None:
        # given — flag_field defaults to False but is NOT in model_fields_set
        opts = ConcreteOptions()

        # when
        args = opts.convert_to_cli_args()

        # then
        assert "--flag-field" not in args
        assert "--flag-field=0" not in args

    def test_only_explicitly_set_fields_serialized(self) -> None:
        # given
        opts = ConcreteOptions(int_field=5)

        # when
        args = opts.convert_to_cli_args()

        # then
        # flag_field=False by default, should not appear
        assert "--flag-field" not in args
        assert args == ["--int-field=5"]


class TestNoneValue:
    """None values should produce no output."""

    def test_none_emits_nothing(self) -> None:
        # given
        opts = ConcreteOptions(str_field=None)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == []

    def test_none_bool_field_emits_nothing(self) -> None:
        # given
        opts = ConcreteOptions(bool_field=None)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == []


class TestNumericValues:
    """int and float should use --field=value format."""

    def test_int_uses_equals(self) -> None:
        # given
        opts = ConcreteOptions(int_field=42)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--int-field=42"]

    def test_float_uses_equals(self) -> None:
        # given
        opts = ConcreteOptions(float_field=0.2)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--float-field=0.2"]

    def test_zero_int(self) -> None:
        # given
        opts = ConcreteOptions(int_field=0)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--int-field=0"]


class TestStringValue:
    """str values should use --field value (space-separated)."""

    def test_string_uses_space(self) -> None:
        # given
        opts = ConcreteOptions(str_field="gyroid")

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--str-field", "gyroid"]

    def test_string_not_equals(self) -> None:
        # given
        opts = ConcreteOptions(str_field="rectilinear")

        # when
        args = opts.convert_to_cli_args()

        # then
        assert "--str-field=rectilinear" not in args


class TestSupportMaterialRegression:
    """Regression tests for support_material boolean field."""

    def test_support_material_false_emits_equals_zero(self) -> None:
        """support_material=False must produce --support-material=0, not --support-material=False."""
        # given
        opts = SupportMaterialModel(support_material=False)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--support-material=0"]
        assert "False" not in args

    def test_support_material_true_emits_flag_only(self) -> None:
        """support_material=True must produce --support-material (no value)."""
        # given
        opts = SupportMaterialModel(support_material=True)

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == ["--support-material"]

    def test_support_material_default_not_emitted(self) -> None:
        """Default support_material=False (not explicitly set) should not appear."""
        # given
        opts = SupportMaterialModel()

        # when
        args = opts.convert_to_cli_args()

        # then
        assert args == []
