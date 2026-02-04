import { useEffect, useState } from "react";
import { Plus, Bookmark, Clock, Settings, User, FileText, Trash2, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarFooter,
  SidebarHeader,
  useSidebar,
} from "@/components/ui/sidebar";
import { getConversations, deleteConversation, type Conversation } from "@/lib/api";

interface HistoryGroup {
  label: string;
  items: Conversation[];
}

interface AppSidebarProps {
  onNewChat: () => void;
  onSelectConversation: (conversationId: number) => void;
  currentConversationId: number | null;
  refreshTrigger?: number;
}

function groupConversationsByDate(conversations: Conversation[]): HistoryGroup[] {
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const yesterday = new Date(today.getTime() - 24 * 60 * 60 * 1000);
  const lastWeek = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);

  const groups: HistoryGroup[] = [
    { label: "اليوم", items: [] },
    { label: "أمس", items: [] },
    { label: "آخر ٧ أيام", items: [] },
    { label: "أقدم", items: [] },
  ];

  conversations.forEach((conv) => {
    const convDate = new Date(conv.created_at);
    if (convDate >= today) {
      groups[0].items.push(conv);
    } else if (convDate >= yesterday) {
      groups[1].items.push(conv);
    } else if (convDate >= lastWeek) {
      groups[2].items.push(conv);
    } else {
      groups[3].items.push(conv);
    }
  });

  // Filter out empty groups
  return groups.filter((group) => group.items.length > 0);
}

export function AppSidebar({ 
  onNewChat, 
  onSelectConversation, 
  currentConversationId,
  refreshTrigger 
}: AppSidebarProps) {
  const { state } = useSidebar();
  const isCollapsed = state === "collapsed";
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  // Load conversations
  useEffect(() => {
    const loadConversations = async () => {
      try {
        setIsLoading(true);
        const data = await getConversations();
        // Sort by created_at descending (newest first)
        const sorted = data.sort((a, b) => 
          new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
        );
        setConversations(sorted);
      } catch (error) {
        console.error("Failed to load conversations:", error);
      } finally {
        setIsLoading(false);
      }
    };
    loadConversations();
  }, [refreshTrigger]);

  const handleDelete = async (e: React.MouseEvent, convId: number) => {
    e.stopPropagation();
    if (deletingId) return;
    
    try {
      setDeletingId(convId);
      await deleteConversation(convId);
      setConversations((prev) => prev.filter((c) => c.id !== convId));
      
      // If we deleted the current conversation, start a new chat
      if (currentConversationId === convId) {
        onNewChat();
      }
    } catch (error) {
      console.error("Failed to delete conversation:", error);
    } finally {
      setDeletingId(null);
    }
  };

  const historyGroups = groupConversationsByDate(conversations);

  return (
    <Sidebar side="right" className="border-l border-border bg-sidebar">
      <SidebarHeader className="p-4">
        <Button
          onClick={onNewChat}
          className="w-full justify-start gap-3 h-11"
          variant="outline"
        >
          <Plus className="w-5 h-5" />
          {!isCollapsed && <span>محادثة جديدة</span>}
        </Button>
      </SidebarHeader>

      <SidebarContent className="px-2">
        {/* Saved/Bookmarks */}
        <SidebarGroup>
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton className="gap-3 text-muted-foreground hover:text-foreground">
                <Bookmark className="w-4 h-4" />
                {!isCollapsed && <span>ملخصاتي</span>}
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>

        {/* History */}
        <SidebarGroup className="mt-4">
          <SidebarGroupLabel className="flex items-center gap-2 text-xs text-muted-foreground uppercase tracking-wider px-2 mb-2">
            <Clock className="w-3.5 h-3.5" />
            {!isCollapsed && <span>النشاط الأخير</span>}
          </SidebarGroupLabel>
          <SidebarGroupContent className="space-y-4">
            {isLoading ? (
              <div className="flex items-center justify-center py-4">
                <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
              </div>
            ) : historyGroups.length === 0 ? (
              <p className="text-xs text-muted-foreground/70 px-2 text-center py-4">
                لا توجد محادثات بعد
              </p>
            ) : (
              historyGroups.map((group) => (
                <div key={group.label}>
                  {!isCollapsed && (
                    <p className="text-xs text-muted-foreground/70 px-2 mb-1">
                      {group.label}
                    </p>
                  )}
                  <SidebarMenu>
                    {group.items.map((conv) => (
                      <SidebarMenuItem key={conv.id}>
                        <SidebarMenuButton
                          onClick={() => onSelectConversation(conv.id)}
                          className={`gap-3 text-sm text-muted-foreground hover:text-foreground hover:bg-accent truncate group ${
                            currentConversationId === conv.id 
                              ? "bg-accent text-foreground" 
                              : ""
                          }`}
                          title={conv.title}
                        >
                          <FileText className="w-4 h-4 shrink-0" />
                          {!isCollapsed && (
                            <>
                              <span className="truncate flex-1">{conv.title}</span>
                              <Button
                                variant="ghost"
                                size="icon-sm"
                                className="h-6 w-6 opacity-0 group-hover:opacity-100 transition-opacity"
                                onClick={(e) => handleDelete(e, conv.id)}
                                disabled={deletingId === conv.id}
                              >
                                {deletingId === conv.id ? (
                                  <Loader2 className="w-3 h-3 animate-spin" />
                                ) : (
                                  <Trash2 className="w-3 h-3 text-destructive" />
                                )}
                              </Button>
                            </>
                          )}
                        </SidebarMenuButton>
                      </SidebarMenuItem>
                    ))}
                  </SidebarMenu>
                </div>
              ))
            )}
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="p-4 border-t border-border">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
              <User className="w-4 h-4 text-primary" />
            </div>
            {!isCollapsed && (
              <div className="flex flex-col">
                <span className="text-sm font-medium text-foreground">المستخدم</span>
                <span className="text-xs text-muted-foreground">خطة مجانية</span>
              </div>
            )}
          </div>
          {!isCollapsed && (
            <Button variant="ghost" size="icon-sm">
              <Settings className="w-4 h-4 text-muted-foreground" />
            </Button>
          )}
        </div>
      </SidebarFooter>
    </Sidebar>
  );
}
