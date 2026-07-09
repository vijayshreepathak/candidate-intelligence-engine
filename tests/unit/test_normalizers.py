"""Unit tests for normalizers."""


from candidate_transformer.normalizers.email import EmailNormalizer
from candidate_transformer.normalizers.phone import PhoneNormalizer
from candidate_transformer.normalizers.registry import NormalizerRegistry
from candidate_transformer.normalizers.skill import SkillNormalizer


class TestEmailNormalizer:
    def test_valid_email(self) -> None:
        normalizer = EmailNormalizer()
        result = normalizer.normalize("John.Doe@Example.COM")
        assert result.success
        assert result.normalized_value == "john.doe@example.com"

    def test_invalid_email(self) -> None:
        normalizer = EmailNormalizer()
        result = normalizer.normalize("not-an-email")
        assert not result.success
        assert result.normalized_value is None


class TestPhoneNormalizer:
    def test_us_phone(self) -> None:
        normalizer = PhoneNormalizer()
        result = normalizer.normalize("415-555-0142")
        assert result.success
        assert result.normalized_value == "+14155550142"
        assert result.metadata["valid"] is True

    def test_e164_passthrough(self) -> None:
        normalizer = PhoneNormalizer()
        result = normalizer.normalize("+14155550142")
        assert result.success
        assert result.normalized_value == "+14155550142"

    def test_invalid_phone(self) -> None:
        normalizer = PhoneNormalizer()
        result = normalizer.normalize("abc")
        assert not result.success


class TestSkillNormalizer:
    def test_exact_synonym(self) -> None:
        normalizer = SkillNormalizer()
        result = normalizer.normalize("js")
        assert result.success
        assert result.normalized_value == "JavaScript"

    def test_react_variants(self) -> None:
        normalizer = SkillNormalizer()
        for variant in ["reactjs", "react.js", "React"]:
            result = normalizer.normalize(variant)
            assert result.normalized_value == "React"

    def test_python_variants(self) -> None:
        normalizer = SkillNormalizer()
        result = normalizer.normalize("py")
        assert result.normalized_value == "Python"

    def test_unknown_skill_title_case(self) -> None:
        normalizer = SkillNormalizer()
        result = normalizer.normalize("blockchain")
        assert result.success
        assert result.normalized_value == "Blockchain"


class TestNormalizerRegistry:
    def test_auto_detection(self) -> None:
        registry = NormalizerRegistry()
        result = registry.normalize("email", "Test@Email.com")
        assert result.success

    def test_cache(self) -> None:
        registry = NormalizerRegistry()
        registry.normalize("email", "test@test.com")
        assert registry.cache_size == 1
        registry.normalize("email", "test@test.com")
        assert registry.cache_size == 1

    def test_list_normalization(self) -> None:
        registry = NormalizerRegistry()
        results = registry.normalize_list("email", ["a@b.com", "a@b.com", "c@d.com"])
        assert len(results) == 2
