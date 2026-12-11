import { useEffect, useState, type FormEvent } from "react";
import { Plus, Search, Tags, Trash2, UserCheck, X } from "lucide-react";
import { toast } from "sonner";
import {
  useAddNotifierBot,
  useAddNotifierCategory,
  useDeleteNotifierCategory,
  useAddNotifierGroup,
  useDeleteNotifierBot,
  useDeleteNotifierGroup,
  useDiscoverChats,
  useNotifierBots,
  useNotifierGroups,
  useUpdateNotifierBot,
} from "@/entities/group-notifier/api";
import type { DiscoveredChat, NotifierBot } from "@/entities/group-notifier/model/types";
import { ApiError } from "@/shared/api/errors";
import { applyApiError } from "@/shared/lib/apply-api-error";
import { useT } from "@/shared/i18n/I18nContext";
import { PageHeader } from "@/shared/ui/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/shared/ui/card";
import { Button } from "@/shared/ui/button";
import { Input } from "@/shared/ui/input";
import { PasswordInput } from "@/shared/ui/password-input";
import { Textarea } from "@/shared/ui/textarea";
import { Label } from "@/shared/ui/label";
import { Skeleton } from "@/shared/ui/skeleton";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/shared/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/shared/ui/table";
import { Badge } from "@/shared/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/shared/ui/dialog";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/shared/ui/alert-dialog";

/**
 * Рассылка в Telegram-группы (admin). Главное — автопересылка: всё, что
 * пишут боту в личку (текст, кружок, файл, медиа), бот сам копирует во все
 * свои группы. Боты и группы добавляются динамически; хранятся в автономном
 * сервисе notifier/, а не в БД платформы, и никак не связаны с основным
 * ботом заявок (экран «Интеграции»).
 */
export function GroupNotifierPage() {
  const { t } = useT();
  const bots = useNotifierBots();
  const groups = useNotifierGroups();
  const loadError = bots.error ?? groups.error;

  return (
    <section>
      <PageHeader
        breadcrumb={t("groupNotifier.breadcrumb")}
        title={t("groupNotifier.title")}
        subtitle={t("groupNotifier.subtitle")}
      />

      {loadError ? (
        <Card className="p-5">
          <CardContent className="p-0">
            <p className="mb-3 text-sm text-muted-foreground">
              {loadError instanceof ApiError ? loadError.message : t("groupNotifier.loadError")}
            </p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                bots.refetch();
                groups.refetch();
              }}
            >
              {t("common.retry")}
            </Button>
          </CardContent>
        </Card>
      ) : bots.isLoading || groups.isLoading ? (
        <Card className="space-y-3 p-5">
          <Skeleton className="h-5 w-48" />
          <Skeleton className="h-24 w-full" />
        </Card>
      ) : (
        <div className="space-y-4">
          <HowItWorksCard />
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <BotsCard />
            <GroupsCard />
          </div>
        </div>
      )}
    </section>
  );
}

// ── Как это работает ────────────────────────────────────────────────

function HowItWorksCard() {
  const { t } = useT();
  const steps = [t("groupNotifier.step1"), t("groupNotifier.step2"), t("groupNotifier.step3")];
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("groupNotifier.howTitle")}</CardTitle>
      </CardHeader>
      <CardContent>
        <ol className="grid grid-cols-1 gap-3 text-sm md:grid-cols-3">
          {steps.map((s, i) => (
            <li key={i} className="flex gap-3 rounded-md border p-3">
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                {i + 1}
              </span>
              <span>{s}</span>
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  );
}

function BotStatusBadge({ bot }: { bot: NotifierBot }) {
  const { t } = useT();
  if (bot.status === "running") return <Badge variant="success">{t("groupNotifier.statusRunning")}</Badge>;
  if (bot.status === "error")
    return (
      <Badge variant="warning" title={bot.last_error ?? undefined}>
        {t("groupNotifier.statusError")}
      </Badge>
    );
  return <Badge variant="muted">{t("groupNotifier.statusStarting")}</Badge>;
}

/**
 * Типы проблем бота. Бот спрашивает тип после сообщения человека, в группу
 * тип уходит хэштегом (#Suv_toshqini). Пустой список — бот не спрашивает.
 */
function CategoriesDialog({ bot, onClose }: { bot: NotifierBot | null; onClose: () => void }) {
  const { t } = useT();
  const add = useAddNotifierCategory();
  const del = useDeleteNotifierCategory();
  const [name, setName] = useState("");

  const onAdd = (e: FormEvent) => {
    e.preventDefault();
    if (!bot || !name.trim()) return;
    add.mutate(
      { botId: bot.id, name: name.trim() },
      { onSuccess: () => setName(""), onError: (err) => applyApiError(err) },
    );
  };

  return (
    <Dialog open={bot !== null} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("groupNotifier.categoriesTitle", { name: bot?.name ?? "" })}</DialogTitle>
          <DialogDescription>{t("groupNotifier.categoriesDesc")}</DialogDescription>
        </DialogHeader>

        {bot && bot.categories.length > 0 ? (
          <div className="flex max-h-72 flex-wrap gap-2 overflow-y-auto">
            {bot.categories.map((c) => (
              <span
                key={c.id}
                className="inline-flex items-center gap-1 rounded-md border bg-muted/40 py-1 pl-2.5 pr-1 text-sm"
              >
                {c.name}
                <button
                  type="button"
                  className="rounded p-0.5 text-muted-foreground hover:bg-accent hover:text-foreground disabled:opacity-50"
                  aria-label={t("groupNotifier.delete")}
                  disabled={del.isPending}
                  onClick={() =>
                    del.mutate(
                      { botId: bot.id, categoryId: c.id },
                      { onError: (err) => applyApiError(err) },
                    )
                  }
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </span>
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">{t("groupNotifier.categoriesEmpty")}</p>
        )}

        <form onSubmit={onAdd} className="flex gap-2" noValidate>
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={50}
            placeholder={t("groupNotifier.categoryPlaceholder")}
          />
          <Button type="submit" disabled={!name.trim() || add.isPending}>
            <Plus />
            {t("groupNotifier.add")}
          </Button>
        </form>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            {t("groupNotifier.close")}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/** Кто может писать боту: Telegram user id через запятую/пробел. Пусто — любой. */
function SendersDialog({ bot, onClose }: { bot: NotifierBot | null; onClose: () => void }) {
  const { t } = useT();
  const update = useUpdateNotifierBot();
  const [value, setValue] = useState("");
  useEffect(() => {
    if (bot) setValue(bot.allowed_user_ids.join(", "));
  }, [bot]);

  const tokens = value.split(/[\s,;]+/).filter(Boolean);
  const invalid = tokens.some((x) => !/^\d+$/.test(x));

  const onSave = () =>
    bot &&
    update.mutate(
      { id: bot.id, allowed_user_ids: [...new Set(tokens.map(Number))] },
      {
        onSuccess: () => {
          toast.success(t("groupNotifier.sendersSaved"));
          onClose();
        },
        onError: (e) => applyApiError(e),
      },
    );

  return (
    <Dialog open={bot !== null} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("groupNotifier.sendersTitle", { name: bot?.name ?? "" })}</DialogTitle>
          <DialogDescription>{t("groupNotifier.sendersDesc")}</DialogDescription>
        </DialogHeader>
        <Textarea
          value={value}
          onChange={(e) => setValue(e.target.value)}
          rows={3}
          placeholder="123456789, 987654321"
        />
        {invalid ? <p className="text-sm text-destructive">{t("groupNotifier.sendersInvalid")}</p> : null}
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={update.isPending}>
            {t("common.cancel")}
          </Button>
          <Button onClick={onSave} disabled={invalid || update.isPending}>
            {update.isPending ? t("common.saving") : t("groupNotifier.save")}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Боты ────────────────────────────────────────────────────────────

function BotsCard() {
  const { t } = useT();
  const bots = useNotifierBots().data ?? [];
  const add = useAddNotifierBot();
  const del = useDeleteNotifierBot();
  const [token, setToken] = useState("");
  const [name, setName] = useState("");
  const [toDelete, setToDelete] = useState<NotifierBot | null>(null);
  const [editSenders, setEditSenders] = useState<NotifierBot | null>(null);
  const [editCategoriesId, setEditCategoriesId] = useState<string | null>(null);
  // Берём бота из свежего списка, чтобы диалог видел изменения сразу.
  const editCategories = bots.find((b) => b.id === editCategoriesId) ?? null;

  const onAdd = (e: FormEvent) => {
    e.preventDefault();
    add.mutate(
      { token: token.trim(), name: name.trim() || null },
      {
        onSuccess: (b) => {
          toast.success(t("groupNotifier.botAdded", { username: b.username }));
          setToken("");
          setName("");
        },
        onError: (err) => applyApiError(err),
      },
    );
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("groupNotifier.botsTitle")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <form onSubmit={onAdd} className="space-y-3" noValidate>
          <div className="space-y-1.5">
            <Label htmlFor="gn-bot-token">{t("groupNotifier.botToken")}</Label>
            <PasswordInput
              id="gn-bot-token"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              autoComplete="off"
              placeholder="123456789:AAH…"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="gn-bot-name">{t("groupNotifier.botName")}</Label>
            <Input id="gn-bot-name" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <Button type="submit" size="sm" disabled={!token.trim() || add.isPending}>
            {add.isPending ? t("groupNotifier.verifying") : t("groupNotifier.addBot")}
          </Button>
          <p className="text-xs text-muted-foreground">{t("groupNotifier.botHint")}</p>
        </form>

        {bots.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("groupNotifier.noBots")}</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t("groupNotifier.colName")}</TableHead>
                <TableHead>{t("groupNotifier.colToken")}</TableHead>
                <TableHead className="w-10" />
              </TableRow>
            </TableHeader>
            <TableBody>
              {bots.map((b) => (
                <TableRow key={b.id}>
                  <TableCell>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium">{b.name}</span>
                      <BotStatusBadge bot={b} />
                    </div>
                    <div className="text-xs text-muted-foreground">@{b.username}</div>
                    {b.status === "error" && b.last_error ? (
                      <div className="text-xs text-destructive">{b.last_error}</div>
                    ) : null}
                    <div className="mt-1 text-xs text-muted-foreground">
                      {b.categories.length === 0
                        ? t("groupNotifier.categoriesNone")
                        : t("groupNotifier.categoriesCount", { count: b.categories.length })}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {b.allowed_user_ids.length === 0
                        ? t("groupNotifier.sendersAnyone")
                        : t("groupNotifier.sendersCount", { count: b.allowed_user_ids.length })}
                    </div>
                  </TableCell>
                  <TableCell className="font-mono text-xs">{b.token_masked}</TableCell>
                  <TableCell>
                    <div className="flex">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={t("groupNotifier.categoriesButton")}
                        title={t("groupNotifier.categoriesButton")}
                        onClick={() => setEditCategoriesId(b.id)}
                      >
                        <Tags />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={t("groupNotifier.sendersButton")}
                        title={t("groupNotifier.sendersButton")}
                        onClick={() => setEditSenders(b)}
                      >
                        <UserCheck />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label={t("groupNotifier.delete")}
                        onClick={() => setToDelete(b)}
                      >
                        <Trash2 />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>

      <SendersDialog bot={editSenders} onClose={() => setEditSenders(null)} />
      <CategoriesDialog bot={editCategories} onClose={() => setEditCategoriesId(null)} />

      <ConfirmDelete
        open={toDelete !== null}
        title={t("groupNotifier.deleteBotTitle", { name: toDelete?.name ?? "" })}
        description={t("groupNotifier.deleteBotDesc")}
        pending={del.isPending}
        onCancel={() => setToDelete(null)}
        onConfirm={() =>
          toDelete &&
          del.mutate(toDelete.id, {
            onSuccess: () => setToDelete(null),
            onError: (err) => applyApiError(err),
          })
        }
      />
    </Card>
  );
}

// ── Группы ──────────────────────────────────────────────────────────

function GroupsCard() {
  const { t } = useT();
  const bots = useNotifierBots().data ?? [];
  const groups = useNotifierGroups().data ?? [];
  const add = useAddNotifierGroup();
  const del = useDeleteNotifierGroup();
  const discover = useDiscoverChats();
  const [botId, setBotId] = useState("");
  const [chatId, setChatId] = useState("");
  const [title, setTitle] = useState("");
  const [found, setFound] = useState<DiscoveredChat[] | null>(null);
  const [toDelete, setToDelete] = useState<{ id: string; title: string } | null>(null);

  // Выбранный бот по умолчанию — первый; сбрасываем, если его удалили.
  useEffect(() => {
    if (!bots.some((b) => b.id === botId)) setBotId(bots[0]?.id ?? "");
    setFound(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bots]);

  const botName = (id: string) => bots.find((b) => b.id === id)?.name ?? "—";

  const addGroup = (rawChatId: string, groupTitle: string | null) => {
    const v = rawChatId.trim();
    add.mutate(
      { bot_id: botId, chat_id: /^-?\d+$/.test(v) ? Number(v) : v, title: groupTitle },
      {
        onSuccess: (g) => {
          toast.success(t("groupNotifier.groupAdded", { title: g.title }));
          setChatId("");
          setTitle("");
          setFound((prev) =>
            prev?.map((c) => (c.chat_id === g.chat_id ? { ...c, already_added: true } : c)) ?? null,
          );
        },
        onError: (err) => applyApiError(err),
      },
    );
  };

  const onDiscover = () =>
    discover.mutate(botId, {
      onSuccess: (chats) => {
        setFound(chats);
        if (chats.length === 0) toast.info(t("groupNotifier.nothingFound"));
      },
      onError: (err) => applyApiError(err),
    });

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("groupNotifier.groupsTitle")}</CardTitle>
        <p className="text-sm text-muted-foreground">{t("groupNotifier.groupsHint")}</p>
      </CardHeader>
      <CardContent className="space-y-4">
        <form
          className="space-y-3 rounded-md border p-4"
          noValidate
          onSubmit={(e) => {
            e.preventDefault();
            addGroup(chatId, title.trim() || null);
          }}
        >
          <p className="text-sm font-medium">{t("groupNotifier.addGroupTitle")}</p>
          {bots.length === 0 ? (
            <p className="text-sm text-destructive">{t("groupNotifier.addBotFirst")}</p>
          ) : null}

          <div className="space-y-1.5">
            <Label>{t("groupNotifier.bot")}</Label>
            <Select value={botId} onValueChange={setBotId} disabled={bots.length === 0}>
              <SelectTrigger>
                <SelectValue placeholder={t("groupNotifier.chooseBot")} />
              </SelectTrigger>
              <SelectContent>
                {bots.map((b) => (
                  <SelectItem key={b.id} value={b.id}>
                    {b.name} (@{b.username})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="gn-chat-id">{t("groupNotifier.chatIdLabel")}</Label>
              <Input
                id="gn-chat-id"
                value={chatId}
                onChange={(e) => setChatId(e.target.value)}
                placeholder={t("groupNotifier.chatIdPlaceholder")}
                autoComplete="off"
                disabled={bots.length === 0}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="gn-group-title">{t("groupNotifier.groupTitleLabel")}</Label>
              <Input
                id="gn-group-title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder={t("groupNotifier.groupTitlePlaceholder")}
                disabled={bots.length === 0}
              />
            </div>
          </div>
          <p className="text-xs text-muted-foreground">{t("groupNotifier.chatIdHint")}</p>

          <div className="flex flex-wrap gap-2">
            <Button type="submit" size="sm" disabled={!chatId.trim() || !botId || add.isPending}>
              <Plus />
              {t("groupNotifier.addGroup")}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={onDiscover}
              disabled={!botId || discover.isPending}
            >
              <Search />
              {discover.isPending ? t("groupNotifier.searching") : t("groupNotifier.discover")}
            </Button>
          </div>
          <p className="text-xs text-muted-foreground">{t("groupNotifier.discoverHint")}</p>

          {found && found.length > 0 ? (
            <ul className="divide-y rounded-md border">
              {found.map((c) => (
                <li key={c.chat_id} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
                  <div className="min-w-0">
                    <div className="truncate font-medium">{c.title}</div>
                    <div className="font-mono text-xs text-muted-foreground">{c.chat_id}</div>
                  </div>
                  {c.already_added ? (
                    <span className="text-xs text-muted-foreground">{t("groupNotifier.alreadyAdded")}</span>
                  ) : (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={add.isPending}
                      onClick={() => addGroup(String(c.chat_id), null)}
                    >
                      {t("groupNotifier.add")}
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          ) : null}
        </form>

        {groups.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("groupNotifier.noGroups")}</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t("groupNotifier.colGroup")}</TableHead>
                <TableHead>{t("groupNotifier.bot")}</TableHead>
                <TableHead className="w-10" />
              </TableRow>
            </TableHeader>
            <TableBody>
              {groups.map((g) => (
                <TableRow key={g.id}>
                  <TableCell>
                    <div className="font-medium">{g.title}</div>
                    <div className="font-mono text-xs text-muted-foreground">{g.chat_id}</div>
                  </TableCell>
                  <TableCell>{botName(g.bot_id)}</TableCell>
                  <TableCell>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label={t("groupNotifier.delete")}
                      onClick={() => setToDelete({ id: g.id, title: g.title })}
                    >
                      <Trash2 />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>

      <ConfirmDelete
        open={toDelete !== null}
        title={t("groupNotifier.deleteGroupTitle", { title: toDelete?.title ?? "" })}
        description={t("groupNotifier.deleteGroupDesc")}
        pending={del.isPending}
        onCancel={() => setToDelete(null)}
        onConfirm={() =>
          toDelete &&
          del.mutate(toDelete.id, {
            onSuccess: () => setToDelete(null),
            onError: (err) => applyApiError(err),
          })
        }
      />
    </Card>
  );
}

// ── Подтверждение удаления ──────────────────────────────────────────

function ConfirmDelete(props: {
  open: boolean;
  title: string;
  description: string;
  pending: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  const { t } = useT();
  return (
    <AlertDialog open={props.open} onOpenChange={(o) => !o && props.onCancel()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{props.title}</AlertDialogTitle>
          <AlertDialogDescription>{props.description}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={props.pending}>{t("common.cancel")}</AlertDialogCancel>
          <AlertDialogAction
            onClick={(e) => {
              e.preventDefault();
              props.onConfirm();
            }}
            disabled={props.pending}
          >
            {t("groupNotifier.delete")}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
