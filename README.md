# TaleAxis Tabletop

Открытый клиент виртуального стола на Rust и Bevy. Сейчас можно открыть
пустую сцену и проверить игровую систему без графики. Встроенный пример
отсчитывает раунды по 6 секунд. «Осколки миров» задают раунды по 12 секунд
через внешний манифест.

## Запуск

Установите [Rust и системные зависимости](docs/development/setup.md).
Cargo загрузит [TaleAxis Engine](https://github.com/TaleAxis/rules-engine)
из GitHub по закреплённой ревизии. Отдельно клонировать движок не требуется.

```sh
cargo run --locked -p taleaxis-client -- --smoke-test
cargo run --locked -p taleaxis-client
```

Первая команда проверяет встроенный пример и завершает работу. Вторая
открывает окно TaleAxis Tabletop с номером версии.

## Проверка другой системы

Сохраните [system.json из пакета «Осколки миров»](https://github.com/TaleAxis/system-shattered-worlds/blob/main/system.json)
и передайте путь к файлу после `--smoke-test`.

```sh
cargo run --locked -p taleaxis-client -- --smoke-test /path/to/system.json
```

Ожидаемый вывод — `Осколки миров (shattered-worlds, v1) · 12 с`.
Система задаёт параметры игры. Для смены манифеста пересборка не нужна.

## Разработка

- [Границы клиента, движка и систем](docs/architecture/workspace.md)
- [Локальные проверки и CI](docs/development/checks.md)
- [Ревью и защита веток](docs/development/review.md)
- [Сборка приложения для macOS и Windows](docs/development/release.md)
- [Руководство разработчика](docs/SUMMARY.md) и [план прототипа](docs/roadmap/stages.md)
