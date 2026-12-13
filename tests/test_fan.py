"""The tests for the switch fan platform."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
import pytest

from homeassistant.components.fan import (
    ATTR_PERCENTAGE,
    DOMAIN as FAN_DOMAIN,
    SERVICE_SET_PERCENTAGE as FAN_SERVICE_SET_PERCENTAGE,
    SERVICE_TURN_OFF as FAN_SERVICE_TURN_OFF,
    SERVICE_TURN_ON as FAN_SERVICE_TURN_ON,
)
from homeassistant.components.switch import (
    DOMAIN as SWITCH_DOMAIN,
    SERVICE_TURN_OFF as SWITCH_SERVICE_TURN_OFF,
    SERVICE_TURN_ON as SWITCH_SERVICE_TURN_ON,
)
from custom_components.switch_fan.const import DOMAIN, LATE_REPORT_WINDOW
from homeassistant.const import (
    ATTR_ENTITY_ID,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.setup import async_setup_component

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
    setup_test_component_platform,
)
from tests.helpers import (
    InterlockedSwitch,
    LaggySwitch,
    MockSwitch,
    get_interlocked_switches,
    get_laggy_switches,
)

SWITCH_FAN = "fan.my_switch_fan"


@pytest.fixture
async def setup_hass(hass: HomeAssistant) -> None:
    """Initialize components."""
    assert await async_setup_component(hass, "homeassistant", {})
    await hass.async_block_till_done()


@pytest.fixture
async def mock_switch_entity_ids(
    hass: HomeAssistant, mock_switch_entities: list[MockSwitch]
) -> list[str]:
    """Mock switch entities and return their entity IDs."""
    setup_test_component_platform(hass, SWITCH_DOMAIN, mock_switch_entities)

    assert await async_setup_component(
        hass, SWITCH_DOMAIN, {"switch": {"platform": "test"}}
    )
    await hass.async_block_till_done()

    return [mse.entity_id for mse in mock_switch_entities]


@pytest.fixture
async def setup_config_entry(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> MockConfigEntry:
    """Mock config entry."""
    config_entry = MockConfigEntry(
        data={},
        domain=DOMAIN,
        options={
            "entities": mock_switch_entity_ids,
            "name": "My switch fan",
        },
        title="My switch fan",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_state(hass: HomeAssistant, mock_switch_entity_ids: list[str]) -> None:
    """Test handling of state.

    The switch fan state is on if at least one group member is on.
    Otherwise, the switch fan state is off.
    """
    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 33

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SWITCH_SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: mock_switch_entity_ids},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_OFF
    assert state.attributes.get(ATTR_PERCENTAGE) == 0


@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_turn_off(hass: HomeAssistant, mock_switch_entity_ids: list[str]) -> None:
    """Test handling of state.

    The switch fan state is on if at least one group member is on.
    Otherwise, the switch fan state is off.
    """
    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_OFF

    assert all(
        hass.states.get(entity_id).state == STATE_OFF
        for entity_id in mock_switch_entity_ids
    )


@pytest.mark.parametrize(
    "mock_switch_entities",
    [
        [
            MockSwitch("switch.low", STATE_OFF),
            MockSwitch("switch.medium", STATE_OFF),
            MockSwitch("switch.high", STATE_OFF),
        ]
    ],
)
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_turn_on_when_off(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """Test handling of state.

    The switch fan state is on if at least one group member is on.
    Otherwise, the switch fan state is off.
    """
    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_OFF

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 33

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_ON
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[2]).state == STATE_OFF


@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_turn_on_when_on(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """Test handling of state.

    The switch fan state is on if at least one group member is on.
    Otherwise, the switch fan state is off.
    """

    config_entry = MockConfigEntry(
        data={},
        domain=DOMAIN,
        options={
            "entities": mock_switch_entity_ids,
            "name": "My switch fan",
        },
        title="My switch fan",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 33

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_ON
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[2]).state == STATE_OFF


@pytest.mark.parametrize(
    "mock_switch_entities",
    [
        [
            MockSwitch("switch.low", STATE_OFF),
            MockSwitch("switch.medium", STATE_OFF),
            MockSwitch("switch.high", STATE_OFF),
        ]
    ],
)
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_turn_on_with_percentage(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """Test handling of state.

    The switch fan state is on if at least one group member is on.
    Otherwise, the switch fan state is off.
    """
    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_OFF
    assert state.attributes.get(ATTR_PERCENTAGE) == 0

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: 66},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 66

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_ON
    assert hass.states.get(mock_switch_entity_ids[2]).state == STATE_OFF


@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_set_percentage(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """Test handling of state.

    The switch fan state is on if at least one group member is on.
    Otherwise, the switch fan state is off.
    """
    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 33

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: 66},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 66

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_ON
    assert hass.states.get(mock_switch_entity_ids[2]).state == STATE_OFF

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: 100},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 100

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[2]).state == STATE_ON

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: 0},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_OFF
    assert state.attributes.get(ATTR_PERCENTAGE) == 0

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[2]).state == STATE_OFF


@pytest.mark.parametrize(
    "mock_switch_entities",
    [
        [
            MockSwitch("switch.low", STATE_OFF),
            MockSwitch("switch.medium", STATE_OFF),
            MockSwitch("switch.high", STATE_OFF),
        ]
    ],
)
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_turn_on_resumes_last_speed(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """Turning on without a speed resumes the last speed the fan ran at."""
    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: 100},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH_FAN).attributes.get(ATTR_PERCENTAGE) == 100

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_OFF
    assert state.attributes.get("last_percentage") == 100

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_ON
    assert state.attributes.get(ATTR_PERCENTAGE) == 100

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_OFF
    assert hass.states.get(mock_switch_entity_ids[2]).state == STATE_ON


@pytest.mark.parametrize(
    "mock_switch_entities",
    [
        [
            MockSwitch("switch.low", STATE_OFF),
            MockSwitch("switch.medium", STATE_OFF),
            MockSwitch("switch.high", STATE_OFF),
        ]
    ],
)
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_remembers_speed_set_outside_fan(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """A speed selected by switching a member directly is also remembered."""
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SWITCH_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: mock_switch_entity_ids[1]},
        blocking=True,
    )
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SWITCH_SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: mock_switch_entity_ids[1]},
        blocking=True,
    )
    await hass.async_block_till_done()

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.attributes.get(ATTR_PERCENTAGE) == 66
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_ON


@pytest.mark.parametrize(
    "mock_switch_entities",
    [
        [
            MockSwitch("switch.low", STATE_OFF),
            MockSwitch("switch.medium", STATE_OFF),
            MockSwitch("switch.high", STATE_OFF),
        ]
    ],
)
async def test_last_speed_restored_after_restart(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """The remembered speed survives a Home Assistant restart."""
    mock_restore_cache(
        hass,
        [State(SWITCH_FAN, STATE_OFF, {"last_percentage": 66})],
    )
    assert await async_setup_component(hass, "homeassistant", {})
    config_entry = MockConfigEntry(
        data={},
        domain=DOMAIN,
        options={
            "entities": mock_switch_entity_ids,
            "name": "My switch fan",
        },
        title="My switch fan",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(SWITCH_FAN)
    assert state.state == STATE_OFF
    assert state.attributes.get("last_percentage") == 66

    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert hass.states.get(SWITCH_FAN).attributes.get(ATTR_PERCENTAGE) == 66
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_ON


@pytest.mark.parametrize("mock_switch_entities", [get_interlocked_switches()])
@pytest.mark.usefixtures("setup_hass")
async def test_interlocked_set_percentage(
    hass: HomeAssistant,
    mock_switch_entities: list[InterlockedSwitch],
    mock_switch_entity_ids: list[str],
) -> None:
    """An interlocked controller gets only turn_on commands on a speed change."""
    config_entry = MockConfigEntry(
        data={},
        domain=DOMAIN,
        options={
            "entities": mock_switch_entity_ids,
            "name": "My switch fan",
            "interlocked": True,
        },
        title="My switch fan",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    for percentage, active in ((33, 0), (66, 1), (100, 2), (33, 0)):
        await hass.services.async_call(
            FAN_DOMAIN,
            FAN_SERVICE_SET_PERCENTAGE,
            {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: percentage},
            blocking=True,
        )
        await hass.async_block_till_done()

        state = hass.states.get(SWITCH_FAN)
        assert state.state == STATE_ON
        assert state.attributes.get(ATTR_PERCENTAGE) == percentage
        assert [
            hass.states.get(entity_id).state for entity_id in mock_switch_entity_ids
        ] == [STATE_ON if i == active else STATE_OFF for i in range(3)]

    assert [switch.turn_off_calls for switch in mock_switch_entities] == [0, 0, 0]

    # Turning the fan off still turns the switches off.
    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: SWITCH_FAN},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH_FAN).state == STATE_OFF


@pytest.mark.parametrize("mock_switch_entities", [get_interlocked_switches()])
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_not_interlocked_turns_other_speeds_off(
    hass: HomeAssistant,
    mock_switch_entities: list[InterlockedSwitch],
) -> None:
    """Without the option, a speed change also turns the other speeds off."""
    await hass.services.async_call(
        FAN_DOMAIN,
        FAN_SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: 66},
        blocking=True,
    )
    await hass.async_block_till_done()

    assert [switch.turn_off_calls for switch in mock_switch_entities] == [1, 0, 1]


def three_speeds_off() -> list[list[MockSwitch]]:
    """Return new low, medium and high switches, all off, for one test."""
    return [
        [
            MockSwitch("switch.low", STATE_OFF),
            MockSwitch("switch.medium", STATE_OFF),
            MockSwitch("switch.high", STATE_OFF),
        ]
    ]


async def _press(hass: HomeAssistant, entity_id: str) -> None:
    """Turn a speed switch on outside the fan, as a wall panel does."""
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SWITCH_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )
    await hass.async_block_till_done()


@pytest.mark.parametrize("mock_switch_entities", three_speeds_off())
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_panel_press_turns_other_speeds_off(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """A speed turned on outside the fan turns the other speeds off."""
    for active, percentage in ((0, 33), (1, 66), (2, 100)):
        await _press(hass, mock_switch_entity_ids[active])

        assert [
            hass.states.get(entity_id).state for entity_id in mock_switch_entity_ids
        ] == [STATE_ON if i == active else STATE_OFF for i in range(3)]
        state = hass.states.get(SWITCH_FAN)
        assert state.state == STATE_ON
        assert state.attributes.get(ATTR_PERCENTAGE) == percentage


@pytest.mark.parametrize("mock_switch_entities", three_speeds_off())
@pytest.mark.usefixtures("setup_hass")
async def test_panel_press_interlocked_leaves_switches(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """With the interlocked option, the fan leaves the switch-off to the controller."""
    config_entry = MockConfigEntry(
        data={},
        domain=DOMAIN,
        options={
            "entities": mock_switch_entity_ids,
            "name": "My switch fan",
            "interlocked": True,
        },
        title="My switch fan",
    )
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    await _press(hass, mock_switch_entity_ids[0])
    await _press(hass, mock_switch_entity_ids[1])

    assert hass.states.get(mock_switch_entity_ids[0]).state == STATE_ON
    assert hass.states.get(mock_switch_entity_ids[1]).state == STATE_ON


@pytest.mark.parametrize("mock_switch_entities", three_speeds_off())
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_switch_back_from_unavailable_is_not_a_press(
    hass: HomeAssistant, mock_switch_entity_ids: list[str]
) -> None:
    """A speed switch that comes back on from unavailable turns nothing off."""
    low, medium, _ = mock_switch_entity_ids
    await _press(hass, low)

    # The medium switch reconnects and reports on.
    hass.states.async_set(medium, STATE_UNAVAILABLE)
    await hass.async_block_till_done()
    hass.states.async_set(medium, STATE_ON)
    await hass.async_block_till_done()

    assert hass.states.get(low).state == STATE_ON
    assert hass.states.get(medium).state == STATE_ON


def _speed_states(hass: HomeAssistant, entity_ids: list[str]) -> list[str]:
    return [hass.states.get(entity_id).state for entity_id in entity_ids]


@pytest.mark.parametrize("mock_switch_entities", [get_laggy_switches()])
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_late_report_after_panel_press_keeps_new_speed(
    hass: HomeAssistant, mock_switch_entities: list[LaggySwitch], mock_switch_entity_ids: list[str]
) -> None:
    """A late 'on' report of the old speed is not a press of that speed."""
    low, medium, _ = mock_switch_entity_ids
    await _press(hass, low)
    await _press(hass, medium)

    assert _speed_states(hass, mock_switch_entity_ids) == [STATE_OFF, STATE_ON, STATE_OFF]
    assert hass.states.get(SWITCH_FAN).attributes.get(ATTR_PERCENTAGE) == 66


@pytest.mark.parametrize("mock_switch_entities", [get_laggy_switches()])
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_late_report_after_fan_speed_change_keeps_new_speed(
    hass: HomeAssistant, mock_switch_entities: list[LaggySwitch], mock_switch_entity_ids: list[str]
) -> None:
    """A late 'on' report after a speed change through the fan is ignored too."""
    for percentage in (33, 66):
        await hass.services.async_call(
            FAN_DOMAIN,
            FAN_SERVICE_SET_PERCENTAGE,
            {ATTR_ENTITY_ID: SWITCH_FAN, ATTR_PERCENTAGE: percentage},
            blocking=True,
        )
        await hass.async_block_till_done()

    assert _speed_states(hass, mock_switch_entity_ids) == [STATE_OFF, STATE_ON, STATE_OFF]
    assert hass.states.get(SWITCH_FAN).attributes.get(ATTR_PERCENTAGE) == 66


@pytest.mark.parametrize("mock_switch_entities", [get_laggy_switches()])
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_press_after_late_report_window_is_a_press(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_switch_entities: list[LaggySwitch],
    mock_switch_entity_ids: list[str],
) -> None:
    """Once the window has passed, pressing the old speed again selects it."""
    low, medium, _ = mock_switch_entity_ids
    await _press(hass, low)
    await _press(hass, medium)

    freezer.tick(timedelta(seconds=LATE_REPORT_WINDOW.total_seconds() + 1))
    await _press(hass, low)

    assert _speed_states(hass, mock_switch_entity_ids) == [STATE_ON, STATE_OFF, STATE_OFF]
    assert hass.states.get(SWITCH_FAN).attributes.get(ATTR_PERCENTAGE) == 33


@pytest.mark.parametrize("mock_switch_entities", three_speeds_off())
@pytest.mark.usefixtures("setup_hass")
@pytest.mark.usefixtures("setup_config_entry")
async def test_quick_re_press_takes_effect_after_window(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_switch_entity_ids: list[str],
) -> None:
    """Re-pressing a speed the fan just turned off is a press once it stays on."""
    low, medium, _ = mock_switch_entity_ids
    await _press(hass, low)
    await _press(hass, medium)  # the fan turns low off
    await _press(hass, low)  # pressed again at once: might be a late report

    assert _speed_states(hass, mock_switch_entity_ids) == [STATE_ON, STATE_ON, STATE_OFF]

    freezer.tick(LATE_REPORT_WINDOW)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert _speed_states(hass, mock_switch_entity_ids) == [STATE_ON, STATE_OFF, STATE_OFF]
    assert hass.states.get(SWITCH_FAN).attributes.get(ATTR_PERCENTAGE) == 33
