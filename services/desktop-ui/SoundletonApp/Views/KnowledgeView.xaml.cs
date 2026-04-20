using SoundletonApp.ViewModels;
using System.Windows.Controls;
using System.Windows.Input;

namespace SoundletonApp.Views;

public partial class KnowledgeView : UserControl
{
    public KnowledgeView()
    {
        InitializeComponent();
    }

    private KnowledgeViewModel ViewModel => (KnowledgeViewModel)DataContext;

    // Allow pressing Enter in the question box to trigger the Ask command
    private void QuestionBox_KeyDown(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.Enter && ViewModel.AskCommand.CanExecute(null))
        {
            _ = ViewModel.AskCommand.ExecuteAsync(null);
            e.Handled = true;
        }
    }
}
