import { memo, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  AutoComplete,
  Button,
  DatePicker,
  Empty,
  Form,
  type FormInstance,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Select,
  Space,
  Spin,
  Switch,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import {
  DeleteOutlined,
  EditOutlined,
  PlusOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs, { type Dayjs } from 'dayjs';
import { CurrencyInput } from '../components/CurrencyInput';
import { apiFetch, ensureSession } from '../utils/api';

interface TourRecord {
  id: number;
  operator_id: number;
  title: string;
  destination_id: number;
  departure_city_id: number;
  departure_city: string;
  hotel_name: string;
  room_type: string;
  meal_type: string;
  start_date: string;
  nights: number;
  tourists: number;
  description: string;
  is_available: boolean;
  client_price: number;
  commission_percent: number;
  agency_price: number;
  agency_commission: number;
}

interface TourOperator {
  id: number;
  name: string;
}

interface Country {
  id: number;
  name: string;
  slug: string;
}

interface Destination {
  id: number;
  name: string;
  slug: string;
  country_id: number;
  parent_id: number | null;
}

interface DepartureCity {
  id: number;
  name: string;
}

interface TourFormValues {
  operator_id: number;
  title: string;
  destination_id: number;
  departure_city_id: number;
  hotel_name: string;
  room_type: string;
  meal_type: string;
  start_date: Dayjs;
  nights: number;
  tourists: number;
  description?: string;
  is_available: boolean;
  client_price: string;
  commission_percent: number;
}

interface TourFilters {
  search: string;
  destinationId?: number;
  departureCityId?: number;
  minPrice: number | null;
  maxPrice: number | null;
  availability: string;
  sort: string;
}

interface TourFilterBarProps {
  destinations: Destination[];
  departureCities: DepartureCity[];
  destinationsById: Map<number, Destination>;
  destinationNames: Map<number, string>;
  countries: Country[];
  resultsCount: number;
  onChange: (filters: TourFilters) => void;
}

const MEAL_TYPES = [
  'Завтрак',
  'Полупансион',
  'Полный пансион',
  'Все включено',
  'Без питания',
];

const EMPTY_TOUR_FILTERS: TourFilters = {
  search: '',
  minPrice: null,
  maxPrice: null,
  availability: 'all',
  sort: 'date_asc',
};

function parseTour(value: unknown): TourRecord | null {
  if (typeof value !== 'object' || value === null) return null;
  const tour = value as Record<string, unknown>;
  const numericFields = [
    'client_price',
    'commission_percent',
    'agency_price',
    'agency_commission',
  ] as const;
  const parsedAmounts = Object.fromEntries(
    numericFields.map((field) => {
      const value = tour[field];
      const parsed =
        typeof value === 'number'
          ? value
          : typeof value === 'string' && value.trim() !== ''
            ? Number(value)
            : Number.NaN;
      return [field, parsed];
    }),
  ) as Record<(typeof numericFields)[number], number>;

  if (
    typeof tour.id !== 'number' ||
    typeof tour.operator_id !== 'number' ||
    typeof tour.title !== 'string' ||
    typeof tour.destination_id !== 'number' ||
    typeof tour.departure_city_id !== 'number' ||
    typeof tour.departure_city !== 'string' ||
    typeof tour.hotel_name !== 'string' ||
    typeof tour.room_type !== 'string' ||
    typeof tour.meal_type !== 'string' ||
    typeof tour.start_date !== 'string' ||
    typeof tour.nights !== 'number' ||
    typeof tour.tourists !== 'number' ||
    typeof tour.description !== 'string' ||
    typeof tour.is_available !== 'boolean' ||
    Object.values(parsedAmounts).some((amount) => !Number.isFinite(amount))
  ) {
    return null;
  }

  return {
    id: tour.id,
    operator_id: tour.operator_id,
    title: tour.title,
    destination_id: tour.destination_id,
    departure_city_id: tour.departure_city_id,
    departure_city: tour.departure_city,
    hotel_name: tour.hotel_name,
    room_type: tour.room_type,
    meal_type: tour.meal_type,
    start_date: tour.start_date,
    nights: tour.nights,
    tourists: tour.tourists,
    description: tour.description,
    is_available: tour.is_available,
    ...parsedAmounts,
  };
}

function parseTourList(value: unknown): TourRecord[] | null {
  if (!Array.isArray(value)) return null;
  const tours = value.map(parseTour);
  if (tours.some((tour) => tour === null)) return null;
  return tours.filter((tour): tour is TourRecord => tour !== null);
}

function isOperatorList(value: unknown): value is TourOperator[] {
  return (
    Array.isArray(value) &&
    value.every(
      (item) =>
        typeof item === 'object' &&
        item !== null &&
        typeof item.id === 'number' &&
        typeof item.name === 'string',
    )
  );
}

function isCountryList(value: unknown): value is Country[] {
  return (
    Array.isArray(value) &&
    value.every(
      (item) =>
        typeof item === 'object' &&
        item !== null &&
        typeof item.id === 'number' &&
        typeof item.name === 'string' &&
        typeof item.slug === 'string',
    )
  );
}

function isDestinationList(value: unknown): value is Destination[] {
  return (
    Array.isArray(value) &&
    value.every(
      (item) =>
        typeof item === 'object' &&
        item !== null &&
        typeof item.id === 'number' &&
        typeof item.name === 'string' &&
        typeof item.slug === 'string' &&
        typeof item.country_id === 'number' &&
        (typeof item.parent_id === 'number' || item.parent_id === null),
    )
  );
}

function isDepartureCityList(value: unknown): value is DepartureCity[] {
  return (
    Array.isArray(value) &&
    value.every(
      (item) =>
        typeof item === 'object' &&
        item !== null &&
        typeof item.id === 'number' &&
        typeof item.name === 'string',
    )
  );
}

function calculateCommission(price = 0, percent = 0): number {
  return Math.round((price * percent + Number.EPSILON) / 100 * 100) / 100;
}

function formatCurrency(value: number): string {
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: 'RUB',
    maximumFractionDigits: 2,
  }).format(value);
}

function parseClientPrice(value: string): number {
  return Number(value.replace(',', '.'));
}

const TourFilterBar = memo(function TourFilterBar({
  destinations,
  departureCities,
  destinationsById,
  destinationNames,
  countries,
  resultsCount,
  onChange,
}: TourFilterBarProps) {
  const [search, setSearch] = useState('');
  const [destinationId, setDestinationId] = useState<number>();
  const [destinationSearch, setDestinationSearch] = useState('');
  const [destinationSearchActive, setDestinationSearchActive] = useState(false);
  const [departureCityId, setDepartureCityId] = useState<number>();
  const [departureCitySearch, setDepartureCitySearch] = useState('');
  const [departureCitySearchActive, setDepartureCitySearchActive] = useState(false);
  const [minPrice, setMinPrice] = useState<number | null>(null);
  const [maxPrice, setMaxPrice] = useState<number | null>(null);
  const [availability, setAvailability] = useState('all');
  const [sort, setSort] = useState('date_asc');

  const countryNames = useMemo(
    () => new Map(countries.map((country) => [country.id, country.name])),
    [countries],
  );
  const destinationOptions = useMemo(
    () =>
      destinations.map((destination) => ({
        value: String(destination.id),
        label: destinationNames.get(destination.id) ?? destination.name,
      })),
    [destinationNames, destinations],
  );
  const departureCityOptions = useMemo(
    () =>
      departureCities.map((city) => ({
        value: String(city.id),
        label: city.name,
      })),
    [departureCities],
  );
  const filteredDestinationOptions = useMemo(() => {
    const query = destinationSearch.trim().toLocaleLowerCase();
    if (!query) return [];
    return destinationOptions.filter(({ value }) => {
      const destination = destinationsById.get(Number(value));
      if (!destination) return false;
      const parent = destination.parent_id
        ? destinationsById.get(destination.parent_id)
        : undefined;
      const country = countryNames.get(destination.country_id);
      return [destination.name, parent?.name, country]
        .filter(Boolean)
        .join(' ')
        .toLocaleLowerCase()
        .includes(query);
    }).slice(0, 50);
  }, [countryNames, destinationOptions, destinationSearch, destinationsById]);
  const filteredDepartureCityOptions = useMemo(() => {
    const query = departureCitySearch.trim().toLocaleLowerCase();
    if (!query) return [];
    return departureCityOptions
      .filter(({ label }) => label.toLocaleLowerCase().includes(query))
      .slice(0, 50);
  }, [departureCityOptions, departureCitySearch]);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      onChange({
        search,
        destinationId,
        departureCityId,
        minPrice,
        maxPrice,
        availability,
        sort,
      });
    }, 250);
    return () => window.clearTimeout(timeout);
  }, [
    availability,
    departureCityId,
    destinationId,
    maxPrice,
    minPrice,
    onChange,
    search,
    sort,
  ]);

  function resetFilters() {
    setSearch('');
    setDestinationId(undefined);
    setDestinationSearch('');
    setDestinationSearchActive(false);
    setDepartureCityId(undefined);
    setDepartureCitySearch('');
    setDepartureCitySearchActive(false);
    setMinPrice(null);
    setMaxPrice(null);
    setAvailability('all');
    setSort('date_asc');
  }

  return (
    <Space
      wrap
      size={[12, 12]}
      style={{
        width: '100%',
        padding: 16,
        background: '#fff',
        border: '1px solid #f0f0f0',
        borderRadius: 8,
      }}
    >
      <Input
        allowClear
        aria-label="Поиск тура"
        placeholder="Тур, отель, направление или город"
        maxLength={100}
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        style={{ width: 280 }}
      />
      <AutoComplete
        allowClear
        aria-label="Направление"
        value={destinationSearch}
        open={destinationSearchActive && destinationSearch.trim().length > 0}
        options={filteredDestinationOptions}
        placeholder="Направление"
        filterOption={false}
        onChange={(value) => {
          setDestinationSearch(value);
          setDestinationSearchActive(true);
          setDestinationId(undefined);
        }}
        onSelect={(value) => {
          const destination = destinationsById.get(Number(value));
          if (!destination) return;
          setDestinationId(destination.id);
          setDestinationSearch(destination.name);
          setDestinationSearchActive(false);
        }}
        style={{ width: 220 }}
      />
      <AutoComplete
        allowClear
        aria-label="Город вылета"
        value={departureCitySearch}
        open={departureCitySearchActive && departureCitySearch.trim().length > 0}
        options={filteredDepartureCityOptions}
        placeholder="Город вылета"
        filterOption={false}
        onChange={(value) => {
          setDepartureCitySearch(value);
          setDepartureCitySearchActive(true);
          setDepartureCityId(undefined);
        }}
        onSelect={(value) => {
          const city = departureCities.find((item) => item.id === Number(value));
          if (!city) return;
          setDepartureCityId(city.id);
          setDepartureCitySearch(city.name);
          setDepartureCitySearchActive(false);
        }}
        style={{ width: 190 }}
      />
      <InputNumber
        aria-label="Минимальная цена"
        min={0}
        placeholder="Цена от"
        value={minPrice}
        onChange={setMinPrice}
        style={{ width: 130 }}
      />
      <InputNumber
        aria-label="Максимальная цена"
        min={0}
        placeholder="Цена до"
        value={maxPrice}
        onChange={setMaxPrice}
        style={{ width: 130 }}
      />
      <Select
        aria-label="Наличие тура"
        value={availability}
        onChange={setAvailability}
        options={[
          { value: 'all', label: 'Любое наличие' },
          { value: 'true', label: 'Только доступные' },
          { value: 'false', label: 'Недоступные' },
        ]}
        style={{ width: 170 }}
      />
      <Select
        aria-label="Сортировка туров"
        value={sort}
        onChange={setSort}
        options={[
          { value: 'date_asc', label: 'Сначала ближайшие' },
          { value: 'date_desc', label: 'Сначала дальние' },
          { value: 'price_asc', label: 'Сначала дешевле' },
          { value: 'price_desc', label: 'Сначала дороже' },
          { value: 'title_asc', label: 'По названию' },
        ]}
        style={{ width: 190 }}
      />
      <Button onClick={resetFilters}>Сбросить</Button>
      <Typography.Text type="secondary">
        Найдено: {resultsCount}
      </Typography.Text>
    </Space>
  );
});

function TourPriceSummary({ form }: { form: FormInstance<TourFormValues> }) {
  const clientPrice = parseClientPrice(Form.useWatch('client_price', form) ?? '');
  const commissionPercent = Form.useWatch('commission_percent', form) ?? 0;
  const agencyCommission = calculateCommission(clientPrice, commissionPercent);
  const agencyPrice = Math.round((clientPrice - agencyCommission) * 100) / 100;

  return (
    <Alert
      type="info"
      showIcon
      title={
        <Space orientation="vertical" size={0}>
          <span>Стоимость для агентства: {formatCurrency(agencyPrice)}</span>
          <span>Комиссия турагентства: {formatCurrency(agencyCommission)}</span>
        </Space>
      }
      style={{ marginBottom: 16 }}
    />
  );
}

interface TourReferenceFieldProps {
  form: FormInstance<TourFormValues>;
  destinations: Destination[];
  destinationsById: Map<number, Destination>;
  countryNames: Map<number, string>;
  departureCities: DepartureCity[];
}

const TourDestinationField = memo(function TourDestinationField({
  form,
  destinations,
  destinationsById,
  countryNames,
}: Pick<
  TourReferenceFieldProps,
  'form' | 'destinations' | 'destinationsById' | 'countryNames'
>) {
  const [search, setSearch] = useState(() => {
    const destinationId = form.getFieldValue('destination_id');
    return typeof destinationId === 'number'
      ? destinationsById.get(destinationId)?.name ?? ''
      : '';
  });
  const [searchActive, setSearchActive] = useState(false);
  const options = useMemo(
    () =>
      destinations.map((destination) => {
        const parent = destination.parent_id
          ? destinationsById.get(destination.parent_id)
          : undefined;
        const country = countryNames.get(destination.country_id);
        return {
          value: String(destination.id),
          label: (
            <div style={{ lineHeight: 1.4 }}>
              <div>{destination.name}</div>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                {[parent?.name, country].filter(Boolean).join(' · ')}
              </Typography.Text>
            </div>
          ),
        };
      }),
    [countryNames, destinations, destinationsById],
  );
  const filteredAutoCompleteOptions = useMemo(() => {
    const query = search.trim().toLocaleLowerCase();
    if (!query) return [];
    return options
      .filter((option) => {
        const destination = destinationsById.get(Number(option.value));
        if (!destination) return false;
        const parent = destination.parent_id
          ? destinationsById.get(destination.parent_id)
          : undefined;
        return [
          destination.name,
          parent?.name,
          countryNames.get(destination.country_id),
        ]
          .filter(Boolean)
          .join(' ')
          .toLocaleLowerCase()
          .includes(query);
      })
      .slice(0, 50);
  }, [countryNames, destinationsById, options, search]);

  return (
    <>
      <Form.Item noStyle shouldUpdate>
        {({ getFieldError }) => {
          const errors = getFieldError('destination_id');
          const destinationId = form.getFieldValue('destination_id') as
            | number
            | undefined;
          const destination = destinationId
            ? destinationsById.get(destinationId)
            : undefined;
          const parent = destination?.parent_id
            ? destinationsById.get(destination.parent_id)
            : undefined;
          const context = [
            parent?.name,
            destination ? countryNames.get(destination.country_id) : undefined,
          ]
            .filter(Boolean)
            .join(' · ');
          return (
            <Form.Item
              label="Направление"
              required
              validateStatus={errors.length ? 'error' : undefined}
              help={errors[0]}
            >
              <Space direction="vertical" size={2} style={{ width: '100%' }}>
                <AutoComplete
                  value={search}
                  open={searchActive && search.trim().length > 0}
                  options={filteredAutoCompleteOptions}
                  placeholder="Начните вводить название направления"
                  filterOption={false}
                  onChange={(value) => {
                    setSearch(value);
                    setSearchActive(true);
                    form.setFields([
                      { name: 'destination_id', value: undefined, errors: [] },
                    ]);
                  }}
                  onSelect={(value) => {
                    const selected = destinationsById.get(Number(value));
                    if (!selected) return;
                    setSearch(selected.name);
                    setSearchActive(false);
                    form.setFieldsValue({ destination_id: selected.id });
                  }}
                />
                {context && (
                  <Typography.Text
                    type="secondary"
                    style={{ fontSize: 12, paddingInline: 11 }}
                  >
                    {context}
                  </Typography.Text>
                )}
              </Space>
            </Form.Item>
          );
        }}
      </Form.Item>
      <Form.Item
        name="destination_id"
        hidden
        rules={[{ required: true, message: 'Выберите направление из списка' }]}
      >
        <Input />
      </Form.Item>
    </>
  );
});

const TourDepartureCityField = memo(function TourDepartureCityField({
  form,
  departureCities,
}: Pick<TourReferenceFieldProps, 'form' | 'departureCities'>) {
  const [search, setSearch] = useState(() => {
    const cityId = form.getFieldValue('departure_city_id');
    return departureCities.find((city) => city.id === cityId)?.name ?? '';
  });
  const [searchActive, setSearchActive] = useState(false);
  const options = useMemo(
    () =>
      departureCities.map((city) => ({
        value: String(city.id),
        label: city.name,
      })),
    [departureCities],
  );
  const filteredOptions = useMemo(() => {
    const query = search.trim().toLocaleLowerCase();
    if (!query) return [];
    return options
      .filter((city) => city.label.toLocaleLowerCase().includes(query))
      .slice(0, 50);
  }, [options, search]);

  return (
    <>
      <Form.Item noStyle shouldUpdate>
        {({ getFieldError }) => {
          const errors = getFieldError('departure_city_id');
          return (
            <Form.Item
              label="Город вылета"
              required
              validateStatus={errors.length ? 'error' : undefined}
              help={errors[0]}
            >
              <AutoComplete
                value={search}
                open={searchActive && search.trim().length > 0}
                options={filteredOptions}
                placeholder="Начните вводить город вылета"
                filterOption={false}
                onChange={(value) => {
                  setSearch(value);
                  setSearchActive(true);
                  form.setFields([
                    { name: 'departure_city_id', value: undefined, errors: [] },
                  ]);
                }}
                onSelect={(value) => {
                  const city = departureCities.find(
                    (item) => item.id === Number(value),
                  );
                  if (!city) return;
                  setSearch(city.name);
                  setSearchActive(false);
                  form.setFieldsValue({ departure_city_id: city.id });
                }}
              />
            </Form.Item>
          );
        }}
      </Form.Item>
      <Form.Item
        name="departure_city_id"
        hidden
        rules={[{ required: true, message: 'Выберите город вылета из списка' }]}
      >
        <Input />
      </Form.Item>
    </>
  );
});

function ToursPage({ canManage = true }: { canManage?: boolean }) {
  const [tours, setTours] = useState<TourRecord[]>([]);
  const [operators, setOperators] = useState<TourOperator[]>([]);
  const [countries, setCountries] = useState<Country[]>([]);
  const [destinations, setDestinations] = useState<Destination[]>([]);
  const [departureCities, setDepartureCities] = useState<DepartureCity[]>([]);
  const [catalogsLoaded, setCatalogsLoaded] = useState(false);
  const [filters, setFilters] = useState<TourFilters>(EMPTY_TOUR_FILTERS);
  const [filterResetKey, setFilterResetKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedTour, setSelectedTour] = useState<TourRecord | null>(null);
  const today = dayjs().startOf('day');
  const editingPastTour =
    !!selectedTour && dayjs(selectedTour.start_date).isBefore(today, 'day');
  const [form] = Form.useForm<TourFormValues>();
  const [messageApi, contextHolder] = message.useMessage();
  useEffect(() => {
    const controller = new AbortController();

    async function loadData() {
      setCatalogsLoaded(false);
      setError(null);
      try {
        const [
          operatorResponse,
          countryResponse,
          destinationResponse,
          departureCityResponse,
        ] = await Promise.all([
          apiFetch('/api/tour-operators/', { signal: controller.signal }),
          apiFetch('/api/countries', { signal: controller.signal }),
          apiFetch('/api/destinations', { signal: controller.signal }),
          apiFetch('/api/departures', { signal: controller.signal }),
        ]);
        if (
          !operatorResponse.ok ||
          !countryResponse.ok ||
          !destinationResponse.ok ||
          !departureCityResponse.ok
        ) {
          throw new Error('Не удалось загрузить туры или справочники');
        }

        const [
          operatorData,
          countryData,
          destinationData,
          departureCityData,
        ]: unknown[] =
          await Promise.all([
            operatorResponse.json(),
            countryResponse.json(),
            destinationResponse.json(),
            departureCityResponse.json(),
          ]);
        if (
          !isOperatorList(operatorData) ||
          !isCountryList(countryData) ||
          !isDestinationList(destinationData) ||
          !isDepartureCityList(departureCityData)
        ) {
          throw new Error('Сервер вернул данные в неожиданном формате');
        }
        setOperators(operatorData);
        setCountries(countryData);
        setDestinations(destinationData);
        setDepartureCities(departureCityData);
        setCatalogsLoaded(true);
      } catch (loadError) {
        if (loadError instanceof Error && loadError.name === 'AbortError') return;
        setError(
          loadError instanceof Error
            ? loadError.message
            : 'Не удалось загрузить туры',
        );
      }
    }

    void loadData();
    return () => controller.abort();
  }, [reloadKey]);

  useEffect(() => {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => {
      async function loadTours() {
        setLoading(true);
        setError(null);
        try {
          const separator = filters.sort.indexOf('_');
          const sortBy = filters.sort.slice(0, separator);
          const sortOrder = filters.sort.slice(separator + 1);
          const params = new URLSearchParams({ sort_by: sortBy, sort_order: sortOrder });
          if (filters.search.trim()) params.set('search', filters.search.trim());
          if (filters.destinationId !== undefined) {
            params.set('destination_id', String(filters.destinationId));
          }
          if (filters.departureCityId !== undefined) {
            params.set('departure_city_id', String(filters.departureCityId));
          }
          if (filters.minPrice !== null) {
            params.set('min_price', String(filters.minPrice));
          }
          if (filters.maxPrice !== null) {
            params.set('max_price', String(filters.maxPrice));
          }
          if (filters.availability !== 'all') {
            params.set('is_available', filters.availability);
          }

          const response = await apiFetch(`/api/tours/?${params}`, {
            signal: controller.signal,
          });
          if (!response.ok) {
            const errorData: unknown = await response.json();
            const detail =
              typeof errorData === 'object' &&
              errorData !== null &&
              'detail' in errorData &&
              typeof errorData.detail === 'string'
                ? errorData.detail
                : `Не удалось загрузить туры (${response.status})`;
            throw new Error(detail);
          }
          const data: unknown = await response.json();
          const parsedTours = parseTourList(data);
          if (!parsedTours) {
            throw new Error('Сервер вернул данные в неожиданном формате');
          }
          setTours(parsedTours);
        } catch (loadError) {
          if (loadError instanceof Error && loadError.name === 'AbortError') return;
          setError(
            loadError instanceof Error
              ? loadError.message
              : 'Не удалось загрузить туры',
          );
        } finally {
          if (!controller.signal.aborted) setLoading(false);
        }
      }

      void loadTours();
    }, 0);

    return () => {
      window.clearTimeout(timeout);
      controller.abort();
    };
  }, [
    filters,
    reloadKey,
  ]);

  const operatorNames = useMemo(
    () => new Map(operators.map((operator) => [operator.id, operator.name])),
    [operators],
  );
  const countryNames = useMemo(
    () => new Map(countries.map((country) => [country.id, country.name])),
    [countries],
  );
  const destinationsById = useMemo(
    () => new Map(destinations.map((destination) => [destination.id, destination])),
    [destinations],
  );
  const destinationNames = useMemo(
    () =>
      new Map(
        destinations.map((destination) => {
          const parent = destination.parent_id
            ? destinationsById.get(destination.parent_id)
            : undefined;
          const context = parent?.name
            ?? countryNames.get(destination.country_id)
            ?? 'Страна не найдена';
          return [destination.id, `${destination.name}, ${context}`];
        }),
      ),
    [countryNames, destinations, destinationsById],
  );
  async function openCreateModal() {
    if (!canManage) return;
    try {
      if (!(await ensureSession())) return;
    } catch (sessionError) {
      messageApi.error(
        sessionError instanceof Error
          ? sessionError.message
          : 'Не удалось проверить сессию',
      );
      return;
    }
    setSelectedTour(null);
    form.resetFields();
    form.setFieldsValue({ is_available: true, tourists: 2 });
    setModalOpen(true);
  }

  async function openEditModal(tour: TourRecord) {
    if (!canManage) return;
    try {
      if (!(await ensureSession())) return;
    } catch (sessionError) {
      messageApi.error(
        sessionError instanceof Error
          ? sessionError.message
          : 'Не удалось проверить сессию',
      );
      return;
    }
    setSelectedTour(tour);
    form.setFieldsValue({
      ...tour,
      client_price: String(tour.client_price).replace('.', ','),
      meal_type: tour.meal_type,
      start_date: dayjs(tour.start_date),
    });
    setModalOpen(true);
  }

  async function getRequestError(response: Response, action: string): Promise<Error> {
    let detail: unknown;
    try {
      const body: unknown = await response.json();
      if (typeof body === 'object' && body !== null && 'detail' in body) {
        detail = body.detail;
      }
    } catch {
      // The response may not contain JSON.
    }
    return new Error(
      typeof detail === 'string' ? detail : `${action} (HTTP ${response.status})`,
    );
  }

  async function saveTour(values: TourFormValues) {
    setSaving(true);
    setError(null);
    const { start_date, meal_type, ...rest } = values;
    const payload = {
      ...rest,
      client_price: parseClientPrice(values.client_price),
      meal_type,
      description: values.description ?? '',
      start_date: start_date.format('YYYY-MM-DD'),
    };
    try {
      const response = await apiFetch(
        selectedTour ? `/api/tours/${selectedTour.id}` : '/api/tours/',
        {
          method: selectedTour ? 'PUT' : 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        },
      );
      if (!response.ok) {
        throw await getRequestError(
          response,
          `Не удалось ${selectedTour ? 'обновить' : 'создать'} тур`,
        );
      }
      setModalOpen(false);
      setReloadKey((key) => key + 1);
      messageApi.success(selectedTour ? 'Данные тура обновлены' : 'Тур создан');
    } catch (saveError) {
      setError(
        saveError instanceof Error ? saveError.message : 'Не удалось сохранить тур',
      );
    } finally {
      setSaving(false);
    }
  }

  async function deleteTour(tour: TourRecord) {
    setError(null);
    try {
      const response = await apiFetch(`/api/tours/${tour.id}`, { method: 'DELETE' });
      if (!response.ok) {
        throw await getRequestError(response, 'Не удалось удалить тур');
      }
      setReloadKey((key) => key + 1);
      messageApi.success('Тур удален');
    } catch (deleteError) {
      setError(
        deleteError instanceof Error ? deleteError.message : 'Не удалось удалить тур',
      );
    }
  }

  const columns: ColumnsType<TourRecord> = [
    {
      title: 'Тур',
      dataIndex: 'title',
      key: 'title',
      width: 220,
      fixed: 'left',
      render: (title: string, tour) => (
        <Space direction="vertical" size={0}>
          <Typography.Text strong>{title}</Typography.Text>
          <Typography.Text type="secondary">
            {destinationNames.get(tour.destination_id) ?? 'Направление не найдено'}
          </Typography.Text>
        </Space>
      ),
    },
    {
      title: 'Туроператор',
      dataIndex: 'operator_id',
      key: 'operator_id',
      width: 160,
      render: (id: number) => operatorNames.get(id) ?? 'Не найден',
    },
    { title: 'Вылет', dataIndex: 'departure_city', key: 'departure_city', width: 130 },
    {
      title: 'Отель / номер',
      key: 'hotel',
      width: 190,
      render: (_, tour) => `${tour.hotel_name} / ${tour.room_type}`,
    },
    {
      title: 'Начало',
      dataIndex: 'start_date',
      key: 'start_date',
      width: 110,
      render: (date: string) => dayjs(date).format('DD.MM.YYYY'),
    },
    { title: 'Ночей', dataIndex: 'nights', key: 'nights', width: 80 },
    { title: 'Туристов', dataIndex: 'tourists', key: 'tourists', width: 90 },
    {
      title: 'Питание',
      dataIndex: 'meal_type',
      key: 'meal_type',
      width: 160,
      render: (meal: string) => meal,
    },
    {
      title: 'Цена клиенту',
      dataIndex: 'client_price',
      key: 'client_price',
      width: 140,
      render: formatCurrency,
    },
    {
      title: 'Цена агентству',
      dataIndex: 'agency_price',
      key: 'agency_price',
      width: 150,
      render: formatCurrency,
    },
    {
      title: 'Комиссия',
      dataIndex: 'agency_commission',
      key: 'agency_commission',
      width: 140,
      render: formatCurrency,
    },
    {
      title: 'Статус',
      dataIndex: 'is_available',
      key: 'is_available',
      width: 110,
      render: (available: boolean) =>
        available ? <Tag color="green">Доступен</Tag> : <Tag>Недоступен</Tag>,
    },
  ];

  const actionColumn: ColumnsType<TourRecord>[number] = {
      title: 'Действия',
      key: 'actions',
      width: 110,
      fixed: 'right',
      render: (_, tour) => (
        <Space>
          <Button
            aria-label={`Редактировать ${tour.title}`}
            icon={<EditOutlined />}
            onClick={() => openEditModal(tour)}
          />
          <Popconfirm
            title="Удалить тур?"
            description={tour.title}
            okText="Удалить"
            cancelText="Отмена"
            onConfirm={() => deleteTour(tour)}
          >
            <Button
              aria-label={`Удалить ${tour.title}`}
              danger
              icon={<DeleteOutlined />}
            />
          </Popconfirm>
        </Space>
      ),
  };
  if (canManage) columns.push(actionColumn);

  const hasActiveFilters = Boolean(
    filters.search.trim() ||
      filters.destinationId !== undefined ||
      filters.departureCityId !== undefined ||
      filters.minPrice !== null ||
      filters.maxPrice !== null ||
      filters.availability !== 'all',
  );
  const canCreateTour =
    canManage &&
    catalogsLoaded &&
    operators.length > 0 &&
    destinations.length > 0 &&
    departureCities.length > 0;
  const resetFilters = () => {
    setFilters(EMPTY_TOUR_FILTERS);
    setFilterResetKey((key) => key + 1);
  };
  const emptyTableMessage = (
    <div
      style={{
        padding: '32px 16px',
        background: '#fafafa',
        borderRadius: 12,
      }}
    >
      <Empty
        image={Empty.PRESENTED_IMAGE_SIMPLE}
        description={
          <Space direction="vertical" size={4}>
            <Typography.Text strong style={{ fontSize: 16 }}>
              {hasActiveFilters
                ? 'По этим параметрам туры не найдены'
                : 'В каталоге пока нет туров'}
            </Typography.Text>
            <Typography.Text type="secondary">
              {hasActiveFilters
                ? 'Измените запрос или уберите часть фильтров, чтобы увидеть больше предложений.'
                : canManage
                  ? 'Добавьте первый тур — он появится в каталоге и будет доступен для оформления.'
                  : 'Новые предложения появятся здесь, когда менеджер добавит туры в каталог.'}
            </Typography.Text>
          </Space>
        }
      >
        {hasActiveFilters ? (
          <Button onClick={resetFilters}>Сбросить фильтры</Button>
        ) : (
          canCreateTour && (
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => void openCreateModal()}
            >
              Добавить первый тур
            </Button>
          )
        )}
      </Empty>
    </div>
  );
  const tableEmptyMessage = loading ? (
    <Space>
      <Spin size="small" />
      <Typography.Text type="secondary">Загрузка туров…</Typography.Text>
    </Space>
  ) : error ? (
    <Typography.Text type="secondary">
      Не удалось загрузить список туров.
    </Typography.Text>
  ) : (
    emptyTableMessage
  );

  return (
    <>
      {contextHolder}
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <Space
          style={{
            width: '100%',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
          }}
        >
          <div>
            <Typography.Title level={2} style={{ margin: 0 }}>
              Туры
            </Typography.Title>
            <Typography.Text type="secondary">
              Каталог туров и расчеты агентской комиссии
            </Typography.Text>
          </div>
          {canManage && (
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={openCreateModal}
              disabled={
                operators.length === 0 ||
                destinations.length === 0 ||
                departureCities.length === 0
              }
            >
              Добавить тур
            </Button>
          )}
        </Space>
        {error && (
          <Alert
          type="error"
          showIcon
          message={error}
          action={
            <Button
              icon={<ReloadOutlined />}
              onClick={() => setReloadKey((key) => key + 1)}
            >
              Повторить
            </Button>
          }
        />
        )}
        {canManage && catalogsLoaded && operators.length === 0 && (
          <Alert
            type="warning"
            showIcon
            message="Добавьте активного туроператора, чтобы создавать туры."
          />
        )}
        {canManage && catalogsLoaded && destinations.length === 0 && (
          <Alert
            type="warning"
            showIcon
            message="Сначала добавьте направления в справочник."
          />
        )}
        {canManage && catalogsLoaded && departureCities.length === 0 && (
          <Alert
            type="warning"
            showIcon
            message="Сначала добавьте города вылета в справочник."
          />
        )}
        <TourFilterBar
          key={filterResetKey}
          destinations={destinations}
          departureCities={departureCities}
          destinationsById={destinationsById}
          destinationNames={destinationNames}
          countries={countries}
          resultsCount={tours.length}
          onChange={setFilters}
        />
        <Table<TourRecord>
          rowKey="id"
          columns={columns}
          dataSource={tours}
          loading={loading}
          scroll={{ x: 1800 }}
          pagination={{ pageSize: 10, showSizeChanger: true }}
          locale={{ emptyText: tableEmptyMessage }}
        />
      </Space>

      <Modal
        title={selectedTour ? 'Редактировать тур' : 'Новый тур'}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={saving}
        okText="Сохранить"
        cancelText="Отмена"
        width={760}
        destroyOnHidden
      >
        <Form<TourFormValues>
          form={form}
          layout="vertical"
          onFinish={(values) => void saveTour(values)}
        >
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
              gap: '0 16px',
            }}
          >
            <Form.Item
              name="title"
              label="Название тура"
              rules={[{ required: true, whitespace: true, message: 'Введите название тура' }]}
            >
              <Input maxLength={255} />
            </Form.Item>
            <Form.Item
              name="operator_id"
              label="Туроператор"
              rules={[{ required: true, message: 'Выберите туроператора' }]}
            >
              <Select
                showSearch
                optionFilterProp="label"
                options={operators.map((operator) => ({
                  value: operator.id,
                  label: operator.name,
                }))}
              />
            </Form.Item>
            <TourDestinationField
              key={`destination-${modalOpen}-${selectedTour?.id ?? 'new'}`}
              form={form}
              destinations={destinations}
              destinationsById={destinationsById}
              countryNames={countryNames}
            />
            <TourDepartureCityField
              key={`departure-${modalOpen}-${selectedTour?.id ?? 'new'}`}
              form={form}
              departureCities={departureCities}
            />
            <Form.Item
              name="hotel_name"
              label="Название отеля"
              rules={[{ required: true, whitespace: true, message: 'Укажите отель' }]}
            >
              <Input maxLength={255} />
            </Form.Item>
            <Form.Item
              name="room_type"
              label="Тип номера"
              rules={[{ required: true, whitespace: true, message: 'Укажите тип номера' }]}
            >
              <Input maxLength={100} />
            </Form.Item>
            <Form.Item
              name="meal_type"
              label="Тип питания"
              rules={[{ required: true, message: 'Выберите питание' }]}
            >
              <Select
                placeholder="Выберите тип питания"
                options={MEAL_TYPES.map((meal) => ({ value: meal, label: meal }))}
              />
            </Form.Item>
            <Form.Item
              name="start_date"
              label="Дата начала"
              rules={
                editingPastTour
                  ? []
                  : [
                      { required: true, message: 'Выберите дату начала' },
                      {
                        validator: (_, value: Dayjs | undefined) =>
                          !value || !value.isBefore(today, 'day')
                            ? Promise.resolve()
                            : Promise.reject(
                                new Error('Дата начала не может быть раньше текущей даты'),
                              ),
                      },
                    ]
              }
            >
              <DatePicker
                format="DD.MM.YYYY"
                style={{ width: '100%' }}
                disabled={editingPastTour}
                minDate={today}
                disabledDate={(date) => date.isBefore(today, 'day')}
              />
            </Form.Item>
            <Form.Item
              name="nights"
              label="Количество ночей"
              rules={[{ required: true, message: 'Укажите количество ночей' }]}
            >
              <InputNumber min={1} max={30} precision={0} style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item
              name="tourists"
              label="Количество туристов"
              rules={[{ required: true, message: 'Укажите количество туристов' }]}
            >
              <InputNumber min={1} max={100} precision={0} style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item
              name="client_price"
              label="Стоимость для клиента, ₽"
              rules={[
                { required: true, message: 'Укажите стоимость' },
                {
                  validator: (_, value: string | undefined) => {
                    if (!value) return Promise.resolve();
                    if (value && parseClientPrice(value) >= 0.01) return Promise.resolve();
                    return Promise.reject(new Error('Стоимость должна быть больше нуля'));
                  },
                },
              ]}
            >
              <CurrencyInput />
            </Form.Item>
            <Form.Item
              name="commission_percent"
              label="Комиссия оператора, %"
              rules={[{ required: true, message: 'Укажите комиссию' }]}
            >
              <InputNumber min={0} max={100} precision={2} style={{ width: '100%' }} />
            </Form.Item>
          </div>

          <TourPriceSummary form={form} />

          <Form.Item
            name="description"
            label="Описание"
            rules={[{ max: 5000, message: 'Максимум 5000 символов' }]}
          >
            <Input.TextArea rows={3} maxLength={5000} showCount />
          </Form.Item>
          <Form.Item
            name="is_available"
            label="Доступен для продажи"
            valuePropName="checked"
            initialValue
          >
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </>
  );
}

export default ToursPage;
