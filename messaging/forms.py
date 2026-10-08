from django import forms


class MessageForm(forms.Form):
    body = forms.CharField(
        label="Message", max_length=5000,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Write your message…"}),
    )
