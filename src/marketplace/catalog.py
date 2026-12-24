"""The list of every plugin in the marketplace, read from `plugins.toml`."""

import graphlib
import tomllib
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

from marketplace.errors import MarketplaceError

FILE = "plugins.toml"

type Name = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]*$")]
type Text = Annotated[str, StringConstraints(min_length=1)]


class Owner(StrEnum):
    """A GitHub organization whose repositories the marketplace may list."""

    TOMMYSTANDARDS = "tommystandards"
    TJENTIC = "tjentic"


@dataclass(frozen=True, slots=True, order=True)
class Repository:
    """A publisher repository on GitHub."""

    owner: Owner
    name: str

    def __str__(self) -> str:
        return f"{self.owner}/{self.name}"

    @property
    def url(self) -> str:
        return f"https://github.com/{self}.git"

    @classmethod
    def from_url(cls, url: str) -> Self | None:
        """The repository a clone URL names, or None for any other address."""
        for owner in Owner:
            prefix = f"https://github.com/{owner}/"
            if url.startswith(prefix) and url.endswith(".git"):
                return cls(owner, url.removeprefix(prefix).removesuffix(".git"))
        return None


class CatalogError(MarketplaceError):
    """The plugin list cannot be read or breaks one of its rules."""


class Plugin(BaseModel):
    """Where one plugin is published, what it needs and which files select it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    repository: Name
    owner: Owner = Owner.TOMMYSTANDARDS
    path: str = ""
    dependencies: tuple[Name, ...] = ()
    match: tuple[Text, ...] = ()

    @field_validator("path")
    @classmethod
    def _relative(cls, path: str) -> str:
        relative = PurePosixPath(path)
        if path and (
            "\\" in path
            or relative.is_absolute()
            or relative.as_posix() != path
            or ".." in relative.parts
        ):
            raise ValueError("expected a normalized path inside the repository")
        return path

    @property
    def publisher(self) -> Repository:
        return Repository(self.owner, self.repository)

    def source(self, pin: str) -> dict[str, str]:
        """The plugin source both hosts install, pinned to one commit."""
        if self.path:
            return {
                "source": "git-subdir",
                "url": self.publisher.url,
                "path": self.path,
                "sha": pin,
            }
        return {"source": "url", "url": self.publisher.url, "sha": pin}


class Catalog(BaseModel):
    """The marketplace's identity and every plugin in it, in listed order."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: Name
    display_name: Text = Field(alias="display-name")
    owner: Text
    description: Text
    plugins: dict[Name, Plugin] = Field(min_length=1)

    @model_validator(mode="after")
    def _dependencies(self) -> Self:
        graph = {name: plugin.dependencies for name, plugin in self.plugins.items()}
        for name, needs in graph.items():
            if unknown := set(needs).difference(graph):
                raise ValueError(
                    f"{name} depends on unknown {', '.join(sorted(unknown))}"
                )
        try:
            graphlib.TopologicalSorter(graph).prepare()
        except graphlib.CycleError as error:
            raise ValueError(
                "dependencies form a cycle: " + " -> ".join(error.args[1])
            ) from error
        return self

    @property
    def repositories(self) -> list[Repository]:
        return sorted({plugin.publisher for plugin in self.plugins.values()})

    @classmethod
    def read(cls, path: Path) -> Self:
        try:
            return cls.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
        except (OSError, tomllib.TOMLDecodeError, ValidationError) as error:
            raise CatalogError(f"{path}: {error}") from error
